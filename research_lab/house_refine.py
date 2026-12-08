"""Hermes supervises Qwen parameter proposals; independent WebGL grader chooses geometry."""
import os,json,math,subprocess,threading,urllib.request,urllib.error
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from hermes_qwen_runtime import local_hermes_profile,answer_from_evidence,MODEL
out=Path("house-proof");out.mkdir(exist_ok=True)
usage=[];guard=threading.Lock()
class Proxy(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self): self.forward()
    def do_POST(self): self.forward()
    def forward(self):
        try:
            body=self.rfile.read(int(self.headers.get("Content-Length","0"))) if self.command=="POST" else None
            if body and self.path.endswith("/chat/completions"):
                payload=json.loads(body)
                if payload.get("stream"): payload["stream_options"]={"include_usage":True}
                body=json.dumps(payload).encode()
            req=urllib.request.Request("http://127.0.0.1:18081"+self.path,data=body,method=self.command,headers={"Content-Type":"application/json","Authorization":"Bearer local-only"})
            try: response=urllib.request.urlopen(req,timeout=230)
            except urllib.error.HTTPError as ex: response=ex
            with response:
                raw=response.read();typ=response.headers.get("Content-Type","application/json");code=response.status
            if self.path.endswith("/chat/completions"):
                found=None
                try:
                    if "text/event-stream" in typ:
                        for line in raw.decode().splitlines():
                            if line.startswith("data: ") and line[6:]!="[DONE]":
                                item=json.loads(line[6:])
                                if item.get("usage"):found=item["usage"]
                    else: found=json.loads(raw).get("usage")
                except Exception: pass
                with guard:
                    usage.append({"http_status":code,"usage":found})
                    (out/"token-usage.json").write_text(json.dumps(usage,indent=2))
            self.send_response(code);self.send_header("Content-Type",typ);self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
        except Exception as ex:
            self.send_error(502,str(ex)[:160])
proxy=ThreadingHTTPServer(("127.0.0.1",18080),Proxy)
threading.Thread(target=proxy.serve_forever,daemon=True).start()
base=json.loads(Path("cup-3d/house-model.json").read_text())["parameters"]
bounds={"width":[7.5,9],"depth":[5.3,6.8],"ground":[2.5,3.1],"upper":[2.3,2.8],"roof":[2.2,3.1],"overhang":[0.2,0.48],"stoneScale":[0.65,1.05],"beam":[0.16,0.26],"tile":[0.35,0.52],"warmth":[0.85,1.12]}
schema={"type":"json_schema","json_schema":{"name":"house_parameters","strict":True,"schema":{"type":"object","properties":{k:{"type":"number"} for k in bounds},"required":list(bounds),"additionalProperties":False}}}
stable_tmp=Path(os.environ.get("RUNNER_TEMP","/tmp"))/"house-browser-tmp";stable_tmp.mkdir(parents=True,exist_ok=True)
def run(stage,p,optimize=False):
    work=out/stage;work.mkdir(exist_ok=True)
    f=work/"input.json";f.write_text(json.dumps(p))
    mode="optimize" if optimize else "score"
    env=dict(os.environ,TMPDIR=str(stable_tmp),TMP=str(stable_tmp),TEMP=str(stable_tmp))
    subprocess.run(["node","cup-3d/house-qa.mjs",str(work),mode,str(f)],check=True,timeout=200,env=env)
    return json.loads((work/(mode+".json")).read_text())
def save(obj): (out/"refinement.json").write_text(json.dumps(obj,indent=2))
def token_report():
    actual=[x["usage"] for x in usage if x.get("http_status")==200 and isinstance(x.get("usage"),dict)]
    complete=len(actual)>0 and len(actual)==len([x for x in usage if x.get("http_status")==200]) and all(type(x.get("prompt_tokens")) is int and type(x.get("completion_tokens")) is int for x in actual)
    return {"requests":len(usage),"successful_requests":len(actual),"complete":complete,"prompt_tokens":sum(x["prompt_tokens"] for x in actual) if complete else None,"completion_tokens":sum(x["completion_tokens"] for x in actual) if complete else None,"total_tokens":sum(x["prompt_tokens"]+x["completion_tokens"] for x in actual) if complete else None,"note":"Hermes orchestrates Qwen. No double counting; ChatGPT counterfactual savings not measured."}
report={"model":MODEL,"orchestrator":"Hermes Agent","source":"single reference image, estimated proportions, invented interior","attempts":[]}
try:
    baseline=run("baseline",base);report["baseline"]=baseline;best=baseline;save(report)
    with local_hermes_profile():
        for attempt in (1,2,3):
            context={"task":"Refine timber-frame medieval house to match the reference: wide two-story stone ground floor, cream plaster upper floor, dark beams, reddish tiled steep gable roof, two stone chimneys, dormer windows, covered side porch, arched front entry. Interior includes kitchen, great room, dining, two bedrooms, study, washroom, landing, attic. Preserve all rooms and controls.","bounds":bounds,"current":best["parameters"],"metrics":best["metrics"],"previous_attempts":[{"metrics":a.get("metrics"),"error":a.get("error")} for a in report["attempts"]]}
            try:
                reply=answer_from_evidence("Return improved architectural parameters as JSON.",json.dumps(context),"You are a medieval architectural CAD specialist. Return all numeric fields within bounds. Use the proportion metrics and feedback. Do not generate executable code.",schema,max_tokens=450,timeout=150)
                if reply.get("completed") is not True:raise ValueError("Hermes incomplete")
                candidate=json.loads(reply["final_response"])
                if set(candidate)!=set(bounds) or any(type(candidate[k]) not in (int,float) or not math.isfinite(candidate[k]) or not lo<=candidate[k]<=hi for k,(lo,hi) in bounds.items()):raise ValueError("Invalid bounded proposal")
                result=run("refine"+str(attempt),candidate,True);result["qwen_calls"]=reply.get("api_calls");report["attempts"].append(result)
                if result["passed"] and result["metrics"]["proportionScore"]>=best["metrics"]["proportionScore"]:best=result
            except Exception as ex:report["attempts"].append({"error":str(ex)[:400]})
            report["tokens"]=token_report();save(report)
    # Hermes cleanup can remove its own temporary directory. Browser subprocess uses stable runner TMPDIR.
    try:final=run("final",best["parameters"])
    except Exception as ex:report["final_error"]=str(ex)[:400];final=best
    report["final"]=final;report["tokens"]=token_report()
    report["quality_gate"]=bool(final["passed"] and final["metrics"]["proportionScore"]>=baseline["metrics"]["proportionScore"]-1e-8 and any((a.get("qwen_calls") or 0)>0 and a.get("passed") for a in report["attempts"]))
    save(report)
    if not report["quality_gate"]:raise RuntimeError("House quality gate not passed; initial viewer unchanged")
    (out/"house-model.json").write_text(json.dumps({"status":"pipeline-verified","parameters":final["parameters"],"metrics":final["metrics"],"baseline_metrics":baseline["metrics"],"tokens":report["tokens"],"checks":final["checks"],"source_run":os.environ.get("GITHUB_RUN_ID")},indent=2))
finally:
    proxy.shutdown()
