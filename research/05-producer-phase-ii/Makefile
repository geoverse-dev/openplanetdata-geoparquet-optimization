WORK_DIR ?= /tmp/opd-geoparquet-phase2-uy
PYTHON ?= python3

.PHONY: prepare benchmark all clean

prepare:
	$(PYTHON) scripts/prepare_uruguay_candidates.py --work-dir "$(WORK_DIR)"

benchmark:
	$(PYTHON) scripts/benchmark_uruguay_candidates.py --work-dir "$(WORK_DIR)"

all: prepare benchmark

clean:
	@echo "Generated data is external to the repository: $(WORK_DIR)"
	@echo "Remove it explicitly after reviewing the path."
