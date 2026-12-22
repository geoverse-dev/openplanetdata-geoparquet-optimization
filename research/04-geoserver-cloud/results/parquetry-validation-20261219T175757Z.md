# parquetry-validation-20261219T175757Z

[Original archive](../evidence/parquetry-validation-20261219T175757Z.zip). Recomputed directly from archived TSV, responses and logs.

| test | service | http | seconds | bytes | features | cache | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| wfs-pacific-1 | WFS | 200 | 17.324906 | 641 | 0 |  | PASS |
| wfs-pacific-2 | WFS | 200 | 0.390711 | 641 | 0 |  | PASS |
| wfs-ids-1 | WFS | 200 | 42.075750 | 173339 | 982 |  | PASS |
| wfs-ids-2 | WFS | 200 | 1.552937 | 173339 | 982 |  | PASS |
| wfs-secondary-1 | WFS | 200 | 6.494911 | 12048 | 20 |  | PASS |
| wfs-secondary-2 | WFS | 200 | 2.628677 | 12048 | 20 |  | PASS |
| wfs-full-1 | WFS | 200 | 2.734622 | 32334947 | 982 |  | PASS |
| wfs-full-2 | WFS | 200 | 2.508070 | 32334947 | 982 |  | PASS |
| wms-pacific-1 | WMS | 200 | 16.000389 | 6727 |  |  | PASS |
| wms-pacific-2 | WMS | 200 | 0.537111 | 6727 |  |  | PASS |
| wms-full-1 | WMS | 200 | 43.740002 | 231314 |  |  | PASS |
| wms-full-2 | WMS | 200 | 2.660498 | 231314 |  |  | PASS |
| wms-secondary-1 | WMS | 200 | 7.264022 | 23326 |  |  | PASS |
| wms-secondary-2 | WMS | 200 | 2.696906 | 23326 |  |  | PASS |
| wms-adjacent-1 | WMS | 200 | 2.950460 | 252318 |  |  | PASS |
| wms-adjacent-2 | WMS | 200 | 2.874279 | 252318 |  |  | PASS |
| gwc-A-first | WMTS | 400 | 0.072206 | 469 |  |  | FAIL |
| gwc-A-repeat | WMTS | 400 | 0.008199 | 469 |  |  | FAIL |
| gwc-B-first | WMTS | 400 | 0.022886 | 469 |  |  | FAIL |
| gwc-B-repeat | WMTS | 400 | 0.007113 | 469 |  |  | FAIL |
| gwc-C-first | WMTS | 400 | 0.006498 | 469 |  |  | FAIL |
| gwc-C-repeat | WMTS | 400 | 0.007727 | 469 |  |  | FAIL |
| gwc-A-final | WMTS | 400 | 0.006968 | 469 |  |  | FAIL |

## Physical range logs

| Service | Ranges | Payload bytes | Exact duplicates | Bytes in ranges >50 MB | ERROR lines |
| --- | --- | --- | --- | --- | --- |
| wfs | 44 | 852050622 | 0 | 809796126 | 0 |
| wms | 47 | 852050622 | 0 | 809796126 | 0 |
| gwc | 0 | 0 | 0 | 0 | 0 |

Large ranges are a size-based proxy; WKB attribution derives from earlier footer analysis. Not wire traffic.

## Byte equality

| First | Repeat | Equal |
| --- | --- | --- |
| wfs-pacific-1 | wfs-pacific-2 | True |
| wfs-ids-1 | wfs-ids-2 | True |
| wfs-secondary-1 | wfs-secondary-2 | True |
| wfs-full-1 | wfs-full-2 | True |
| wms-pacific-1 | wms-pacific-2 | True |
| wms-full-1 | wms-full-2 | True |
| wms-secondary-1 | wms-secondary-2 | True |
| wms-adjacent-1 | wms-adjacent-2 | True |
| gwc-A-first | gwc-A-repeat | True |
| gwc-B-first | gwc-B-repeat | True |
| gwc-C-first | gwc-C-repeat | True |

## Decoded images

| Request | Dimensions | Mode |
| --- | --- | --- |
| wms-pacific-1 | (512, 512) | RGBA |
| wms-pacific-2 | (512, 512) | RGBA |
| wms-full-1 | (512, 512) | RGBA |
| wms-full-2 | (512, 512) | RGBA |
| wms-secondary-1 | (512, 512) | RGBA |
| wms-secondary-2 | (512, 512) | RGBA |
| wms-adjacent-1 | (512, 512) | RGBA |
| wms-adjacent-2 | (512, 512) | RGBA |

## Runtime evidence

```text
CONTAINER ID   NAME                               CPU %     MEM USAGE / LIMIT     MEM %     NET I/O           BLOCK I/O         PIDS
c3a9d4cc21c5   gscloud_datadir-gwc-1              0.75%     631.5MiB / 8GiB       7.71%     1.33MB / 1.71MB   0B / 35.7MB       74
3d889f45c513   gscloud_datadir-wfs-1              0.88%     2.065GiB / 8GiB       25.81%    896MB / 83.1MB    0B / 53.2MB       81
95fd5af58b7d   gscloud_datadir-wms-1              0.23%     3.204GiB / 8GiB       40.05%    897MB / 19.2MB    0B / 49.1MB       89
c7d466e9354d   gscloud_datadir-wcs-1              0.08%     690.9MiB / 2GiB       33.74%    201MB / 275MB     58.9MB / 96.2MB   75
5c045d3ab8db   gscloud_datadir-restconfig-1       0.06%     679.9MiB / 2GiB       33.20%    201MB / 275MB     28.4MB / 97.1MB   75
ff4d684022cd   gscloud_datadir-wps-1              0.07%     658.8MiB / 2GiB       32.17%    201MB / 275MB     29.9MB / 77.4MB   77
c8fe01e91f26   gscloud_datadir-webui-1            0.08%     863.5MiB / 2GiB       42.17%    201MB / 275MB     198MB / 97.9MB    82
d4369790bdb1   gscloud_datadir-gateway-1          0.11%     519.5MiB / 2GiB       25.36%    415MB / 427MB     136MB / 61.7MB    49
5a935bd2e20a   gscloud_datadir-config-1           0.03%     251.9MiB / 256MiB     98.39%    801kB / 840kB     187MB / 43.9MB    29
f70a6e319dd3   gscloud_datadir-rabbitmq-1         0.10%     139.5MiB / 2GiB       6.81%     4.07MB / 3.22MB   49.4MB / 0B       69
d3a7cd8a709c   gscloud_datadir-acl-1              0.09%     660.4MiB / 2GiB       32.25%    2.73MB / 2.94MB   279MB / 68.2MB    43
9821250ceaf3   gscloud_datadir-keycloak-1         0.21%     473.6MiB / 1GiB       46.25%    779kB / 126B      127MB / 62.4MB    39
1144958106d9   gscloud_datadir-consul-1           5.16%     138.8MiB / 256MiB     54.22%    2.09GB / 1.55GB   152MB / 61.3MB    11
0cf97bb3c014   gscloud_datadir-geodatabase-1      0.00%     94.83MiB / 2GiB       4.63%     5.77MB / 3.55MB   58.8MB / 1.04MB   22
4e8775ac409a   buildx_buildkit_gscloud-builder0   0.01%     113.8MiB / 125.5GiB   0.09%     887kB / 148kB     761MB / 147MB     32

```

## Snapshot headers

```text
HTTP/2 200 
date: Sat, 19 Dec 2026 17:58:01 GMT
content-type: application/vnd.apache.parquet
content-length: 186885240700
accept-ranges: bytes
access-control-allow-origin: *
content-disposition: attachment; filename="planet-latest.osm.parquet"
etag: "ae9afe046605af577bdd47397f1ef292-5570"
last-modified: Sat, 19 Dec 2026 04:36:20 GMT
x-d1-bookmark: 000042a2-00000004-00005146-353dbb817f63759e33c360e8dc0c8c4f
access-control-expose-headers: X-Request-ID,X-D1-Bookmark
x-request-id: 4928eb0e-9f88-42e5-a3fe-79a99984a754
report-to: {"group":"cf-nel","max_age":604800,"endpoints":[{"url":"<CLOUDFLARE_NEL_ENDPOINT>"}]}
nel: {"report_to":"cf-nel","success_fraction":0.0,"max_age":604800}
server: cloudflare
cf-ray: a6c84afc4ba41ea8-EZE
alt-svc: h3=":443"; ma=86400


HTTP/2 200 
date: Sat, 19 Dec 2026 18:00:39 GMT
content-type: application/vnd.apache.parquet
content-length: 186885240700
accept-ranges: bytes
access-control-allow-origin: *
content-disposition: attachment; filename="planet-latest.osm.parquet"
etag: "ae9afe046605af577bdd47397f1ef292-5570"
last-modified: Sat, 19 Dec 2026 04:36:20 GMT
x-d1-bookmark: 000042a2-00000004-00005146-353dbb817f63759e33c360e8dc0c8c4f
access-control-expose-headers: X-Request-ID,X-D1-Bookmark
x-request-id: 4d537bd1-5cd0-4cfe-a301-b9dd92167ebd
report-to: {"group":"cf-nel","max_age":604800,"endpoints":[{"url":"<CLOUDFLARE_NEL_ENDPOINT>"}]}
nel: {"report_to":"cf-nel","success_fraction":0.0,"max_age":604800}
server: cloudflare
cf-ray: a6c84edbbb48c155-EZE
alt-svc: h3=":443"; ma=86400


```
