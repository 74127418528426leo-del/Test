"""Hermes supervises Qwen parameter proposals; independent WebGL grader chooses geometry."""
import os,json,math,subprocess,threading,urllib.request,urllib.error
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from hermes_qwen_runtime import local_hermes_profile,answer_from_evidence,MODEL
out=Path("cup-proof");out.mkdir(exist_ok=True)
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
base=json.loads(Path("cup-3d/model.json").read_text())["parameters"]
bounds={"radius":[1.12,1.43],"height":[1.4,2.05],"baseRatio":[.65,.91],"wall":[.07,.17],"lip":[.035,.10],"handleWidth":[.46,.9],"handleHeight":[.65,1.08],"handleRadius":[.09,.20],"handleY":[.43,.65],"roughness":[.14,.38],"elevation":[10,30],"azimuth":[-12,12]}
schema={"type":"json_schema","json_schema":{"name":"mug_parameters","strict":True,"schema":{"type":"object","properties":{k:{"type":"number"} for k in bounds},"required":list(bounds),"additionalProperties":False}}}
def run(stage,p=None):
    work=out/stage;work.mkdir(exist_ok=True)
    args=["node","cup-3d/qa.mjs",str(work),"optimize" if stage.startswith("refine") else "score"]
    if p is not None:
        f=work/"input.json";f.write_text(json.dumps(p));args.append(str(f))
    subprocess.run(args,check=True,timeout=240)
    return json.loads((work/(args[3]+".json")).read_text())
def save(obj): (out/"refinement.json").write_text(json.dumps(obj,indent=2))
report={"model":MODEL,"orchestrator":"Hermes Agent","source":"coarse silhouette derived from single photograph; no photo uploaded","attempts":[],"baseline":None,"published":False}
try:
    baseline=run("baseline",base);report["baseline"]=baseline;save(report)
    best=baseline
    with local_hermes_profile():
        for attempt in (1,2):
            context={"task":"Match the photographed glossy red mug, hollow flared rim, rounded narrower foot, C-shaped handle near middle-upper body. Real-world dimensions unknown. Propose numeric parameters; independent WebGL renderer will optimize and grade silhouette overlap and aspect. Avoid extreme values.","bounds":bounds,"current":best["parameters"],"metrics":best["metrics"],"target_bbox_ratio":1.37823,"photo_notes":"Handle at right, width about 23% of body width, handle vertical span about 42% of projected mug height. Camera elevated approx 19 degrees. Wide rounded mouth.","previous_attempts":[{"metrics":a.get("metrics"),"error":a.get("error")} for a in report["attempts"]]}
            try:
                reply=answer_from_evidence("Return revised numeric mug parameters in JSON.",json.dumps(context),"You are a ceramic CAD specialist. Use only the evidence and allowed parameter bounds. Return all fields. Do not generate executable code.",schema,max_tokens=500,timeout=150)
                if reply.get("completed") is not True:raise ValueError("Hermes did not complete")
                candidate=json.loads(reply["final_response"])
                if set(candidate)!=set(bounds) or any(type(candidate[k]) not in (int,float) or not math.isfinite(candidate[k]) or not lo<=candidate[k]<=hi for k,(lo,hi) in bounds.items()):raise ValueError("Qwen parameter bounds rejected")
                candidate["color"]=base["color"]
                result=run("refine"+str(attempt),candidate)
                result["qwen_calls"]=reply.get("api_calls");report["attempts"].append(result)
                if result["passed"] and result["metrics"]["score"]>best["metrics"]["score"]:best=result
            except Exception as ex:report["attempts"].append({"error":str(ex)[:400]})
            save(report)
    # A deterministic independent optimization of the best seed ensures monotonic acceptance.
    opt=run("refine-final",best["parameters"])
    if opt["passed"] and opt["metrics"]["score"]>=best["metrics"]["score"]:best=opt
    final=run("final",best["parameters"])
    report["final"]=final
    actual=[x["usage"] for x in usage if x.get("http_status")==200 and isinstance(x.get("usage"),dict)]
    complete=len(actual)==len([x for x in usage if x.get("http_status")==200]) and len(actual)>0 and all(type(x.get("prompt_tokens")) is int and type(x.get("completion_tokens")) is int for x in actual)
    report["tokens"]={"requests":len(usage),"successful_requests":len(actual),"complete":complete,"prompt_tokens":sum(x.get("prompt_tokens") or 0 for x in actual) if complete else None,"completion_tokens":sum(x.get("completion_tokens") or 0 for x in actual) if complete else None,"total_tokens":sum((x.get("prompt_tokens") or 0)+(x.get("completion_tokens") or 0) for x in actual) if complete else None,"note":"Hermes orchestrates Qwen; these are the same inference tokens, not additive. ChatGPT counterfactual savings are not measured."}
    report["quality_gate"]=bool(final["passed"] and final["metrics"]["score"]>=baseline["metrics"]["score"]-1e-6 and final["metrics"]["iou"]>=.80 and any(a.get("qwen_calls",0)>0 for a in report["attempts"] if not a.get("error")))
    save(report)
    if not report["quality_gate"]:raise RuntimeError("Quality gate not passed; initial public model unchanged")
    (out/"model.json").write_text(json.dumps({"status":"pipeline-verified","parameters":final["parameters"],"metrics":final["metrics"],"baseline_metrics":baseline["metrics"],"tokens":report["tokens"],"source_run":os.environ.get("GITHUB_RUN_ID")},indent=2))
finally:
    proxy.shutdown()
