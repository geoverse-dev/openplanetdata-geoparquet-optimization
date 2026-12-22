PARQUETRY_REPO ?= <USER_HOME>/dev/tileverse/parquetry
PARQUETRY_JAVA_HOME ?= $(HOME)/.sdkman/candidates/java/25.0.2-tem
PARQUETRY_DIR := $(CURDIR)/compose/parquetry
PARQUETRY_RUNTIME := $(PARQUETRY_DIR)/runtime
PARQUETRY_PROJECT ?= gscloud_datadir
PARQUETRY_COMPOSE = cd $(CURDIR)/compose && \
	COMPOSE_PROJECT_NAME=$(PARQUETRY_PROJECT) \
	CATALOG_DATADIR_PATH=$(PARQUETRY_RUNTIME)/datadir \
	docker compose -f compose.yml -f catalog-datadir.yml -f compose.logging.yml -f parquetry/compose.yml

.PHONY: parquetry-build
parquetry-build: ## Compile/package the local Parquetry modules used by GeoServer Cloud
	@test -x "$(PARQUETRY_JAVA_HOME)/bin/java" || { echo "Missing Java at $(PARQUETRY_JAVA_HOME)"; exit 1; }
	cd $(PARQUETRY_REPO) && JAVA_HOME=$(PARQUETRY_JAVA_HOME) PATH=$(PARQUETRY_JAVA_HOME)/bin:$$PATH \
		./mvnw -DskipTests -ntp package -pl parquetry-format,parquetry-core,parquetry-catalog,integrations/parquetry-geotools -am

.PHONY: parquetry-prepare
parquetry-prepare: ## Stage local JARs and create the persistent Parquetry catalog runtime
	$(PARQUETRY_DIR)/prepare.sh "$(PARQUETRY_REPO)" "$(PARQUETRY_RUNTIME)"

.PHONY: parquetry-images
parquetry-images: parquetry-prepare ## Build cached WFS/WMS/GWC image overlays with the staged Parquetry JARs
	$(PARQUETRY_COMPOSE) build wfs wms gwc

.PHONY: parquetry-up
parquetry-up: parquetry-images ## Start the complete GeoServer Cloud Parquetry environment and wait for health
	$(PARQUETRY_COMPOSE) up -d --remove-orphans --wait --wait-timeout 300
	@$(MAKE) --no-print-directory parquetry-status

.PHONY: parquetry-rebuild
parquetry-rebuild: parquetry-build parquetry-up ## Recompile local Parquetry and deploy it to GeoServer Cloud

.PHONY: parquetry-down
parquetry-down: ## Stop the Parquetry GeoServer Cloud environment, preserving data and images
	$(PARQUETRY_COMPOSE) down --remove-orphans

.PHONY: parquetry-status
parquetry-status: ## Show service state and validate Parquetry checksums/configuration
	$(PARQUETRY_COMPOSE) ps
	$(PARQUETRY_DIR)/verify.sh "$(PARQUETRY_PROJECT)" "$(PARQUETRY_RUNTIME)"

.PHONY: parquetry-checksums
parquetry-checksums: parquetry-prepare ## Print staged and deployed Parquetry artifact checksums
	$(PARQUETRY_DIR)/verify.sh "$(PARQUETRY_PROJECT)" "$(PARQUETRY_RUNTIME)" --checksums-only
