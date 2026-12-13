PY=python3
dataset:   ; $(PY) -m csbench.prompts
test:      ; $(PY) -m pytest tests -q
mock-run:  ; $(PY) -m csbench.run --models mock:strong,mock:medium,mock:weak --workers 4 --db results/mock_full.db
analyze-mock: ; $(PY) -m csbench.analyze --db results/mock_full.db --out results/analysis_SIMULATED
scale:     ; $(PY) scripts/scale_experiment.py --workers 1,2,4,8,16 --jobs 150 --latency 0.25
chaos:     ; $(PY) scripts/chaos_test.py --tasks 40
# REAL experiment (edit models; export API keys first):
real-run:  ; $(PY) -m csbench.run --models $(MODELS) --workers 8 --db results/real.db --rps 2
analyze-real: ; $(PY) -m csbench.analyze --db results/real.db --out results/analysis_real
