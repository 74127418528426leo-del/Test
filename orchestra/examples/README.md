# Two byte predictors

These are small research checkpoints trained on the WikiText-2 raw training split. Both consume UTF-8 bytes, with a 64-byte training horizon. They are suitable for next-byte tests and may generate nonsense as longer continuations. Neither was trained for chat.

The examples were selected by minimum validation bits per byte within each file budget over the three paired starts. See the [complete trial](../evidence/design.json) and [training run](https://github.com/74127418528426leo-del/Test/actions/runs/51997708273). Results in the project summary use **all three seeds**. The smaller budget missed the predefined comparison limits on two of them.

With the environment from the main guide and the working directory set to `orchestra`, run

```sh
python recurrent.py examples/61-medium_qat.obl "The river" --bytes 60
python recurrent.py examples/29-tight_qat.obl "The river" --bytes 60
```

Data attribution goes to the [WikiText authors and Wikipedia contributors](https://huggingface.co/datasets/Salesforce/wikitext), CC BY-SA 3.0. The checkpoints are trained parameters. No source articles are included.
