ARG BASE_IMAGE=geoservercloud/geoserver-cloud-wfs:3.1.0-SNAPSHOT
FROM ${BASE_IMAGE}

COPY parquetry/runtime/artifacts/parquetry-catalog.jar /opt/app/bin/BOOT-INF/lib/parquetry-catalog-1.0-RC7.jar
COPY parquetry/runtime/artifacts/parquetry-core.jar /opt/app/bin/BOOT-INF/lib/parquetry-core-1.0-RC7.jar
COPY parquetry/runtime/artifacts/parquetry-format.jar /opt/app/bin/BOOT-INF/lib/parquetry-format-1.0-RC7.jar
COPY parquetry/runtime/artifacts/parquetry-geotools.jar /opt/app/bin/BOOT-INF/lib/parquetry-geotools-1.0-RC7.jar
