WORK_DIR ?= /tmp/opd-geoparquet-phase2-uy
PYTHON ?= python3
BENCHMARK_REPO ?= ../../../geoparquet-reader-engine-benchmark
PRODUCER_REPO ?= ../../../openplanetdata-osm
PARQUETRY_RELEASE_VERSION ?= 1.0-RC7
REPEATS ?= 3
WARMUPS ?= 0
MATRIX_OUT ?=
B1_OUT ?=
B1_PROTOCOL ?= config/b1-protocol.json
B1_WINDOWS ?=
B1_DELAY_MS ?= 30
B1_MBPS ?= 500
B4_OUT ?=
B4_WINDOWS ?= config/argentina-b4-windows.csv
B4_DELAY_MS ?= 30
B4_MBPS ?= 500
AR_WORK_DIR ?= /tmp/opd-geoparquet-phase2-ar
TRANSPORT_PROFILE ?= single-sequential
TRANSPORT_PROFILES ?= single-sequential,coalesced,coalesced-parallel-8
CACHE_MODES ?= off,on
COALESCE_GAP_BYTES ?=
COALESCE_MAX_BYTES ?=
TRANSPORT_PARALLELISM ?=
CACHE_MODE ?= off
CACHE_BYTES ?= 2147483648
CACHE_MAX_READ_BYTES ?= 536870912
MATRIX_OUT_ARG = $(if $(MATRIX_OUT),--out "$(MATRIX_OUT)",)
TRANSPORT_ARGS = --transport "$(TRANSPORT_PROFILE)" $(if $(COALESCE_GAP_BYTES),--coalesce-gap-bytes "$(COALESCE_GAP_BYTES)",) $(if $(COALESCE_MAX_BYTES),--coalesce-max-bytes "$(COALESCE_MAX_BYTES)",) $(if $(TRANSPORT_PARALLELISM),--parallelism "$(TRANSPORT_PARALLELISM)",) --cache-mode "$(CACHE_MODE)" --cache-bytes "$(CACHE_BYTES)" --cache-max-read-bytes "$(CACHE_MAX_READ_BYTES)"

.PHONY: prepare benchmark all pages-prepare pages-duckdb pages-parquetry pages \
	uruguay-gp11-staging uruguay-gp11-rewrite uruguay-gp11-pipeline-prepare \
	uruguay-gp11-pipeline uruguay-gp11-duckdb uruguay-gp11-parquetry \
	uruguay-gp11-all uruguay-gp11-paired-prepare uruguay-gp11-paired-duckdb \
	uruguay-gp11-paired-parquetry uruguay-gp11-paired-all \
	uruguay-gp11-paired-reader-matrix uruguay-gp11-full-prepare \
	uruguay-gp11-full-reader-matrix uruguay-gp11-large-rg-prepare \
	uruguay-gp11-large-rg-reader-matrix uruguay-gp11-transport-cache-prepare \
	uruguay-gp11-transport-cache-matrix uruguay-b1-prepare \
	uruguay-b1-matrix argentina-pipeline-prepare argentina-b4-prepare \
	argentina-b4-matrix clean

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
		--benchmark-repo "$(BENCHMARK_REPO)" $(TRANSPORT_ARGS)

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
		--benchmark-repo "$(BENCHMARK_REPO)" $(TRANSPORT_ARGS) \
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
		--benchmark-repo "$(BENCHMARK_REPO)" $(TRANSPORT_ARGS) \
		--manifest-name gp11-paired-manifest.json \
		--candidate-dir gp11-paired-candidates

uruguay-gp11-paired-all: uruguay-gp11-paired-duckdb uruguay-gp11-paired-parquetry

uruguay-gp11-paired-reader-matrix: uruguay-gp11-paired-prepare
	$(MAKE) -C "$(BENCHMARK_REPO)" osm-build-parquetry-release \
		PARQUETRY_RELEASE_VERSION="$(PARQUETRY_RELEASE_VERSION)"
	$(PYTHON) scripts/benchmark_reader_matrix.py --work-dir "$(WORK_DIR)" \
		--benchmark-repo "$(BENCHMARK_REPO)" \
		--release-version "$(PARQUETRY_RELEASE_VERSION)" \
		--repeats "$(REPEATS)" $(TRANSPORT_ARGS) $(MATRIX_OUT_ARG)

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
		--repeats "$(REPEATS)" $(TRANSPORT_ARGS) $(MATRIX_OUT_ARG)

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
		--repeats "$(REPEATS)" $(TRANSPORT_ARGS) $(MATRIX_OUT_ARG)

uruguay-gp11-transport-cache-prepare: uruguay-gp11-full-prepare \
	uruguay-gp11-large-rg-prepare uruguay-gp11-pipeline
	$(PYTHON) scripts/prepare_transport_cache_scope.py --work-dir "$(WORK_DIR)"

uruguay-gp11-transport-cache-matrix: uruguay-gp11-transport-cache-prepare
	$(MAKE) -C "$(BENCHMARK_REPO)" osm-build
	$(MAKE) -C "$(BENCHMARK_REPO)" osm-build-parquetry-release \
		PARQUETRY_RELEASE_VERSION="$(PARQUETRY_RELEASE_VERSION)"
	$(PYTHON) scripts/run_transport_cache_matrix.py --work-dir "$(WORK_DIR)" \
		--benchmark-repo "$(BENCHMARK_REPO)" \
		--release-version "$(PARQUETRY_RELEASE_VERSION)" \
		--repeats "$(REPEATS)" --warmups "$(WARMUPS)" \
		--profiles "$(TRANSPORT_PROFILES)" --cache-modes "$(CACHE_MODES)" \
		--cache-bytes "$(CACHE_BYTES)" \
		--cache-max-read-bytes "$(CACHE_MAX_READ_BYTES)" $(MATRIX_OUT_ARG)

uruguay-b1-prepare: uruguay-gp11-pipeline-prepare
	$(PYTHON) scripts/prepare_b1_candidates.py --work-dir "$(WORK_DIR)" \
		--config config/uruguay-b1-candidates.csv \
		--staging-dir gp11-pipeline \
		--staging-file uy-pipeline-sorted.osm.parquet \
		--pipeline-manifest gp11-pipeline-manifest.json \
		--output-dir gp11-b1-candidates \
		--manifest-name gp11-b1-manifest.json

uruguay-b1-matrix: uruguay-b1-prepare
	$(MAKE) -C "$(BENCHMARK_REPO)" osm-build
	$(MAKE) -C "$(BENCHMARK_REPO)" osm-build-parquetry-release \
		PARQUETRY_RELEASE_VERSION="$(PARQUETRY_RELEASE_VERSION)"
	$(PYTHON) scripts/run_b1_matrix.py --work-dir "$(WORK_DIR)" \
		--benchmark-repo "$(BENCHMARK_REPO)" \
		--release-version "$(PARQUETRY_RELEASE_VERSION)" \
		--manifest-name gp11-b1-manifest.json \
		--candidate-dir gp11-b1-candidates \
		--repeats "$(REPEATS)" --warmups "$(WARMUPS)" \
		--delay-ms "$(B1_DELAY_MS)" --mbps "$(B1_MBPS)" \
		--protocol "$(B1_PROTOCOL)" \
		$(if $(B1_WINDOWS),--windows "$(B1_WINDOWS)",) \
		$(if $(B1_OUT),--out "$(B1_OUT)",)

argentina-pipeline-prepare:
	$(PYTHON) scripts/prepare_uruguay_pipeline.py --work-dir "$(AR_WORK_DIR)" \
		--producer-repo "$(PRODUCER_REPO)" --country AR \
		--staging-dir gp11-pipeline \
		--staging-file ar-pipeline-sorted.osm.parquet \
		--manifest-name ar-pipeline-manifest.json

argentina-b4-prepare: argentina-pipeline-prepare
	$(PYTHON) scripts/prepare_b1_candidates.py --work-dir "$(AR_WORK_DIR)" \
		--config config/uruguay-b1-candidates.csv \
		--staging-dir gp11-pipeline \
		--staging-file ar-pipeline-sorted.osm.parquet \
		--pipeline-manifest ar-pipeline-manifest.json \
		--output-dir gp11-b4-candidates \
		--manifest-name gp11-b4-manifest.json

argentina-b4-matrix: argentina-b4-prepare
	$(MAKE) -C "$(BENCHMARK_REPO)" osm-build
	$(MAKE) -C "$(BENCHMARK_REPO)" osm-build-parquetry-release \
		PARQUETRY_RELEASE_VERSION="$(PARQUETRY_RELEASE_VERSION)"
	$(PYTHON) scripts/run_b1_matrix.py --work-dir "$(AR_WORK_DIR)" \
		--benchmark-repo "$(BENCHMARK_REPO)" \
		--release-version "$(PARQUETRY_RELEASE_VERSION)" \
		--manifest-name gp11-b4-manifest.json \
		--candidate-dir gp11-b4-candidates \
		--matrix-label b4-matrix --report-name b4-report.json \
		--repeats "$(REPEATS)" --warmups "$(WARMUPS)" \
		--delay-ms "$(B4_DELAY_MS)" --mbps "$(B4_MBPS)" \
		--protocol "$(B1_PROTOCOL)" --windows "$(B4_WINDOWS)" \
		$(if $(B4_OUT),--out "$(B4_OUT)",)

clean:
	@echo "Generated data is external to the repository: $(WORK_DIR)"
	@echo "Remove it explicitly after reviewing the path."
