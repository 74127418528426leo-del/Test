# FoldScript Vault

[Instructions for Luna](LUNA.md) · [Pulse](../foldscript-pulse/README.md) · [V5 bench review](../foldscript-v5/BENCH.md) · [Verification workflow](../../.github/workflows/foldscript-vault.yml)

A standalone research tool for the **eight-link, three-loop Braided Vault**. It accepts data from a Phase 3 study and runs an independent C++ implementation of its kinematics, registered stock and contact rules. The private design and art stay with their owner. This tool does not modify a release, publish a card or issue a certificate.

## First run

Use a Linux shell, Python 3.10 or newer and a C++17 compiler (g++ or clang++). The geometric checks use the Python standard library. Work inside this folder. Either set PACK to the absolute path of a supplied research ZIP, or use the path to its third-stage/design.json.

~~~sh
python3 run.py "$PACK" --compare --brief
~~~

The first invocation builds the local C++ worker in a private user cache. Later invocations reuse the compiled binary. Its key includes compiler version, flags, platform and source hashes. Every invocation computes the requested geometry again. The program reads named JSON data from a ZIP without extracting or executing its contents. Comparisons use files in the supplied study. A successful comparison only means that the supplied numerical evidence agrees.

To try this folder without a private study, generate the **synthetic regression fixture** and run the unit tests.

~~~sh
python3 tests/fixture.py > /tmp/loop-control.json
python3 run.py /tmp/loop-control.json --brief
python3 -m unittest discover -s tests -v
g++ -std=c++17 -O2 -ffp-contract=off tests/test_contact.cpp -o /tmp/foldscript-contact-test
/tmp/foldscript-contact-test
~~~

Each execution writes to a unique temporary directory. To retain results, use an existing directory with --out. Save the whole returned directory. Read summary.json for the diagnosis and manifest.json for input and output hashes. A process that completed all requested trials can still contain mechanical failures. A nonzero exit means a run is incomplete. A missing comparison is never a pass.

## Choose the smallest useful experiment

The default audit runs all geometric studies except custom trials. Specify a single one using --suite. Each material and attachment row in a completed motion study is tested until its first detected failure. The tallies record poses actually tested. No rejected pose is credited with later clearance.

| Suite | Question answered |
| --- | --- |
| trace | Where are the 12 joints and the first contact at each nominal angle? |
| replay | Can we reproduce all 2,460 original decisions, labels, failures, depths and fixture movements? Uses 729 reach samples and 16 solid samples. |
| dense | What does checking solids at all 729 angles change? Also checks the closed envelope of all interior solids on surviving rows. |
| stock | Which of 108 paper, flexure, dry glue and cover combinations clear the sampled cycle and the 5 mm outside limit? |
| drift | What happens when the eight cured positions slip independently? All 256 signs at each of seven magnitudes, with nominal parts and stops. |
| pairing | Which two-by-two correlations deserve a test? Runs drift, ranks pairings, tests unequal residuals, and isolates individual attachments. |
| challenge | What changes when the 32 error factors have distinct signs? Tests 1,920 balanced rows with 64 per setting. |
| custom | What happens under a supplied batch of measured or hypothetical errors? |

Use --threads 1 for a serial run. The default uses up to eight workers. --subdivide 2, 4, 8 or 16 increases the regular angular sampling density and retains the fine endpoints. The reference comparison and standalone replay require the original grid. In an audit, the coarse control always stays on that original grid. --compare checks the original tolerance table on replay. In the full audit it additionally checks the 108 material rows and all 729 independent reference poses.

## Supply a test without editing the solver

Save this array as a private plan and run the following command.

~~~sh
python3 run.py "$PACK" --suite custom --plan my-plan.json --subdivide 2 --brief
~~~

~~~json
[
  {"id":"fixed-offset","jig":false,"errors":{"a":-0.025},"stops":{},"slip":{},"stock":[0.22,0.10,0.02,0.45]},
  {"id":"post-cure","jig":true,"errors":{},"stops":{},"slip":{"a":-0.005,"b":0.005},"stock":[0.22,0.10,0.02,0.45]}
]
~~~

Use millimetres. Up to 20,000 unique trial IDs are allowed. Unspecified errors are zero. The supported error range is ±1 mm. For a jig the four stops locate the folded joints, each attachment has at most 3 mm of travel from its raw setting, and slip is applied **once** after setting and before opening. Equal and opposite signs refer to each attachment's own station coordinate. The solver does not make a correlated fixture real.

| Field | Meaning |
| --- | --- |
| errors | Attachment offsets a, b, q, g, qh, q2, j3, k3 and link-length offsets r0, r1, s0, s1, u0, u1, v0, v1 |
| stops | Jig location offsets Cy, Cz, Dy, Dz, Ey, Ez, Fy, Fz |
| slip | Additional post-cure offsets for the eight attachments in the order above |
| stock | Paper, dry flexure with glue, dry laminate glue, and one cover thickness |

No material is deleted to clear a contact. Nominal stock constants in the source design are checked instead of being silently ignored. This architecture fixes the footprint at 190 × 120 mm, the spine offset at 4 mm, mounting pads at 0.4 mm and nominal root lengths at 55 mm. Use custom rows for stock and length errors. Rebuild and review different mechanism types separately. D0, E0 and F0 are historical annotations. The actual points are computed from the manufactured lengths and branch signs.

## Reading the evidence

- The historical study includes 16 single-stop controls per error magnitude for fixed attachments. They change no active dimension of a fixed card. Dense results include a separate denominator for the other 66 cases.
- In the original 32-row balanced screen some stop and attachment signs coincide, and slip can reuse a sign column. Challenge assigns columns 1–16 to part dimensions, 17–24 to stops and 25–32 to post-cure slips. Every pair of columns sees all four sign combinations equally often. Higher-order effects remain unresolved. These rows cannot estimate manufacturing yield.
- The drift mask uses bit 0 for a through bit 7 for k3. A set bit means positive slip. An unset bit means negative slip. Ranking explores all 105 perfect matchings and 16 choices of sign relations per matching. A bitset intersects existing outcomes with the 16 compatible masks at each level. The resulting 1,680 policies are **hypotheses about error correlations**. Ranking adds zero new simulated designs. The ordered score maximizes passing counts at the smallest magnitude first.
- In countertests, the best pairing receives equal and unequal error magnitudes. The 16 rows at 0.010 mm with zero added residual also occur in the training set. The other rows test new settings. A positive correlation requires an actual shared datum. Opposing slips need a physical relation that enforces them. A paper fixture still needs tests of fit, access, bond capacity and removal.
- The solver uses fixed X intervals and a planar YZ model. It constructs trimmed bodies, fixed notches, registered patches, pads, liners and stepped leaves. Broad-phase bounds precede a four-axis separating test. The same-crease and own-bond exceptions match the source. The minimum axial overlap is 1e-8 mm and the contact threshold is 1e-7 mm. Collision depths and fixture movements are compared to 1e-8 mm. These are numerical tolerances. Sampled poses cannot exclude contact between samples, jamming, creep, manual assembly errors or exposed art viewed through an open edge.

## Optional loads and verification

~~~sh
python3 -m pip install 'numpy>=2' 'scipy>=1.14'
python3 loads.py "$PACK" --compare --sweep
python3 benchmark.py "$PACK" --threads 8 --rounds 5
~~~

The optional load study requires matching geometry.json. It solves three force contributions at each of 721 nominal angles and combines them for different assumptions. The linear beam estimate uses a stepped pinned model with 16 elements per segment. Critical capacity scales with the assumed elastic modulus for fixed geometry and bond fraction. The comparison checks compression, capacity, their ratio, torque extrema and first exceedance against nine archived cases. The 405-case sweep includes the original nine. Loads on changed geometry require regenerated outlines. This is an exploratory calculation. It cannot validate paper stiffness, grain, cutouts, contact forces, hysteresis, fatigue, wear or gluing quality.

The benchmark launches new processes, times the first compilation separately, alternates single and parallel repeats and compares every row against the supplied historical data outside the timer. It never runs a submitted script. For a baseline, separately time a reviewed copy of the original tolerance.py with the same inputs, Python, hardware, thread limits and output destination type. Report individual runs, medians and compilation cost. Never multiply results from different workloads.

The public checks use synthetic controls. Verify any private study independently before relying on it. The original V5 solver, print and physical evidence requirements remain in effect.
