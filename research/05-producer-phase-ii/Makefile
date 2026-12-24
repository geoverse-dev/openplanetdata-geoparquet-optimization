WORK_DIR ?= /tmp/opd-geoparquet-phase2-uy
PYTHON ?= python3
BENCHMARK_REPO ?= ../../../geoparquet-reader-engine-benchmark
PRODUCER_REPO ?= ../../../openplanetdata-osm
PARQUETRY_RELEASE_VERSION ?= 1.0-RC7
REPEATS ?= 3

.PHONY: prepare benchmark all pages-prepare pages-duckdb pages-parquetry pages \
	uruguay-gp11-staging uruguay-gp11-rewrite uruguay-gp11-pipeline-prepare \
	uruguay-gp11-pipeline uruguay-gp11-duckdb uruguay-gp11-parquetry \
	uruguay-gp11-all uruguay-gp11-paired-prepare uruguay-gp11-paired-duckdb \
	uruguay-gp11-paired-parquetry uruguay-gp11-paired-all \
	uruguay-gp11-paired-reader-matrix uruguay-gp11-full-prepare \
	uruguay-gp11-full-reader-matrix uruguay-gp11-large-rg-prepare \
	uruguay-gp11-large-rg-reader-matrix clean

prepare:
	$(PYTHON) scripts/prepare_uruguay_candidates.py --work-dir "$(WORK_DIR)"

benchmark:
	$(PYTHON) scripts/benchmark_uruguay_candidates.py --work-dir "$(WORK_DIR)"

all: prepare benchmark

pages-prepare:
	$(PYTHON) scripts/prepare_uruguay_candidates.py --work-dir "$(WORK_DIR)" \
		--config config/uruguay-pages.csv --manifest-name page-manifest.json \
		--candidate-dir page-candidates

pages-duckdb:
	$(PYTHON) scripts/benchmark_uruguay_candidates.py --work-dir "$(WORK_DIR)" \
		--manifest-name page-manifest.json --candidate-dir page-candidates

pages-parquetry:
	$(PYTHON) scripts/benchmark_parquetry_pages.py --work-dir "$(WORK_DIR)" \
		--benchmark-repo "$(BENCHMARK_REPO)"

pages: pages-prepare pages-duckdb pages-parquetry

uruguay-gp11-staging:
	$(PYTHON) scripts/prepare_uruguay_candidates.py --work-dir "$(WORK_DIR)" \
		--config config/uruguay-gp11-staging.csv \
		--manifest-name gp11-staging-manifest.json --candidate-dir gp11-staging

uruguay-gp11-rewrite: uruguay-gp11-staging
	$(PYTHON) scripts/build_indexed_geoparquet11.py --work-dir "$(WORK_DIR)"

uruguay-gp11-pipeline-prepare:
	$(PYTHON) scripts/prepare_uruguay_pipeline.py --work-dir "$(WORK_DIR)" \
		--producer-repo "$(PRODUCER_REPO)"

uruguay-gp11-pipeline: uruguay-gp11-pipeline-prepare
	$(PYTHON) scripts/build_indexed_geoparquet11.py --work-dir "$(WORK_DIR)" \
		--config config/uruguay-gp11-pipeline.csv \
		--staging-dir gp11-pipeline --output-dir gp11-pipeline-candidates \
		--manifest-name gp11-pipeline-indexed-manifest.json

uruguay-gp11-duckdb: uruguay-gp11-pipeline
	$(PYTHON) scripts/benchmark_uruguay_candidates.py --work-dir "$(WORK_DIR)" \
		--manifest-name gp11-pipeline-indexed-manifest.json \
		--candidate-dir gp11-pipeline-candidates

uruguay-gp11-parquetry: uruguay-gp11-pipeline
	$(PYTHON) scripts/benchmark_parquetry_pages.py --work-dir "$(WORK_DIR)" \
		--benchmark-repo "$(BENCHMARK_REPO)" \
		--manifest-name gp11-pipeline-indexed-manifest.json \
		--candidate-dir gp11-pipeline-candidates

uruguay-gp11-all: uruguay-gp11-duckdb uruguay-gp11-parquetry

uruguay-gp11-paired-prepare: uruguay-gp11-pipeline-prepare
	$(PYTHON) scripts/build_indexed_geoparquet11.py --work-dir "$(WORK_DIR)" \
		--config config/uruguay-gp11-paired-index.csv \
		--staging-dir gp11-pipeline --output-dir gp11-paired-candidates \
		--manifest-name gp11-paired-manifest.json

uruguay-gp11-paired-duckdb: uruguay-gp11-paired-prepare
	$(PYTHON) scripts/benchmark_uruguay_candidates.py --work-dir "$(WORK_DIR)" \
		--manifest-name gp11-paired-manifest.json \
		--candidate-dir gp11-paired-candidates

uruguay-gp11-paired-parquetry: uruguay-gp11-paired-prepare
	$(PYTHON) scripts/benchmark_parquetry_pages.py --work-dir "$(WORK_DIR)" \
		--benchmark-repo "$(BENCHMARK_REPO)" \
		--manifest-name gp11-paired-manifest.json \
		--candidate-dir gp11-paired-candidates

uruguay-gp11-paired-all: uruguay-gp11-paired-duckdb uruguay-gp11-paired-parquetry

uruguay-gp11-paired-reader-matrix: uruguay-gp11-paired-prepare
	$(MAKE) -C "$(BENCHMARK_REPO)" osm-build-parquetry-release \
		PARQUETRY_RELEASE_VERSION="$(PARQUETRY_RELEASE_VERSION)"
	$(PYTHON) scripts/benchmark_reader_matrix.py --work-dir "$(WORK_DIR)" \
		--benchmark-repo "$(BENCHMARK_REPO)" \
		--release-version "$(PARQUETRY_RELEASE_VERSION)" \
		--repeats "$(REPEATS)"

uruguay-gp11-full-prepare: uruguay-gp11-paired-prepare
	$(PYTHON) scripts/prepare_full_comparison.py --work-dir "$(WORK_DIR)"

uruguay-gp11-full-reader-matrix: uruguay-gp11-full-prepare
	$(MAKE) -C "$(BENCHMARK_REPO)" osm-build-parquetry-release \
		PARQUETRY_RELEASE_VERSION="$(PARQUETRY_RELEASE_VERSION)"
	$(PYTHON) scripts/benchmark_reader_matrix.py --work-dir "$(WORK_DIR)" \
		--benchmark-repo "$(BENCHMARK_REPO)" \
		--release-version "$(PARQUETRY_RELEASE_VERSION)" \
		--manifest-name gp11-full-comparison-manifest.json \
		--candidate-dir gp11-full-comparison-candidates \
		--repeats "$(REPEATS)"

uruguay-gp11-large-rg-prepare: uruguay-gp11-pipeline-prepare
	$(PYTHON) scripts/build_indexed_geoparquet11.py --work-dir "$(WORK_DIR)" \
		--config config/uruguay-gp11-large-rowgroups.csv \
		--staging-dir gp11-pipeline --output-dir gp11-large-rg-candidates \
		--manifest-name gp11-large-rg-manifest.json
	$(PYTHON) scripts/prepare_full_comparison.py --work-dir "$(WORK_DIR)" \
		--paired-manifest gp11-large-rg-manifest.json \
		--optimized-dir gp11-large-rg-candidates \
		--optimized-noindex uy-optimized-rg122880-rp4096-noindex \
		--optimized-indexed uy-optimized-rg122880-rp4096-indexed \
		--output-dir gp11-large-rg-comparison-candidates \
		--manifest-name gp11-large-rg-comparison-manifest.json

uruguay-gp11-large-rg-reader-matrix: uruguay-gp11-large-rg-prepare
	$(MAKE) -C "$(BENCHMARK_REPO)" osm-build-parquetry-release \
		PARQUETRY_RELEASE_VERSION="$(PARQUETRY_RELEASE_VERSION)"
	$(PYTHON) scripts/benchmark_reader_matrix.py --work-dir "$(WORK_DIR)" \
		--benchmark-repo "$(BENCHMARK_REPO)" \
		--release-version "$(PARQUETRY_RELEASE_VERSION)" \
		--manifest-name gp11-large-rg-comparison-manifest.json \
		--candidate-dir gp11-large-rg-comparison-candidates \
		--repeats "$(REPEATS)"

clean:
	@echo "Generated data is external to the repository: $(WORK_DIR)"
	@echo "Remove it explicitly after reviewing the path."
