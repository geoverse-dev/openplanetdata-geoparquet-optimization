# parquetry-validation-20261219T180643Z

[Original archive](../evidence/parquetry-validation-20261219T180643Z.zip). Recomputed directly from archived TSV, responses and logs.

| test | service | http | seconds | bytes | features | cache | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| gwc-A-first | WMTS | 200 | 54.375980 | 19819 |  | MISS | PASS |
| gwc-A-repeat | WMTS | 200 | 0.010516 | 19819 |  | HIT | PASS |
| gwc-B-first | WMTS | 200 | 0.008621 | 24230 |  | HIT | PASS |
| gwc-B-repeat | WMTS | 200 | 0.007366 | 24230 |  | HIT | PASS |
| gwc-C-first | WMTS | 200 | 3.001531 | 5416 |  | MISS | PASS |
| gwc-C-repeat | WMTS | 200 | 0.008110 | 5416 |  | HIT | PASS |
| gwc-A-final | WMTS | 200 | 0.008932 | 19819 |  | HIT | PASS |

## Physical range logs

| Service | Ranges | Payload bytes | Exact duplicates | Bytes in ranges >50 MB | ERROR lines |
| --- | --- | --- | --- | --- | --- |
| wfs | 0 | 0 | 0 | 0 | 0 |
| wms | 0 | 0 | 0 | 0 | 0 |
| gwc | 37 | 847225949 | 0 | 809796126 | 0 |

Large ranges are a size-based proxy; WKB attribution derives from earlier footer analysis. Not wire traffic.

## Byte equality

| First | Repeat | Equal |
| --- | --- | --- |
| gwc-A-first | gwc-A-repeat | True |
| gwc-B-first | gwc-B-repeat | True |
| gwc-C-first | gwc-C-repeat | True |

## Decoded images

| Request | Dimensions | Mode |
| --- | --- | --- |
| gwc-A-first | (256, 256) | RGBA |
| gwc-A-repeat | (256, 256) | RGBA |
| gwc-B-first | (256, 256) | RGBA |
| gwc-B-repeat | (256, 256) | RGBA |
| gwc-C-first | (256, 256) | RGBA |
| gwc-C-repeat | (256, 256) | RGBA |
| gwc-A-final | (256, 256) | RGBA |

## Runtime evidence

```text
CONTAINER ID   NAME                               CPU %     MEM USAGE / LIMIT     MEM %     NET I/O           BLOCK I/O         PIDS
c3a9d4cc21c5   gscloud_datadir-gwc-1              0.49%     2.53GiB / 8GiB        31.62%    893MB / 19.7MB    8.19kB / 37.4MB   93
3d889f45c513   gscloud_datadir-wfs-1              1.18%     2.066GiB / 8GiB       25.82%    897MB / 84.7MB    0B / 53.9MB       81
95fd5af58b7d   gscloud_datadir-wms-1              0.23%     2.777GiB / 8GiB       34.71%    898MB / 20.7MB    0B / 49.2MB       83
c7d466e9354d   gscloud_datadir-wcs-1              0.37%     690.9MiB / 2GiB       33.74%    202MB / 277MB     58.9MB / 96.5MB   75
5c045d3ab8db   gscloud_datadir-restconfig-1       0.08%     679.9MiB / 2GiB       33.20%    202MB / 276MB     28.4MB / 97.4MB   75
ff4d684022cd   gscloud_datadir-wps-1              0.08%     658.8MiB / 2GiB       32.17%    202MB / 277MB     29.9MB / 77.4MB   77
c8fe01e91f26   gscloud_datadir-webui-1            0.07%     863.5MiB / 2GiB       42.17%    202MB / 277MB     198MB / 98.2MB    82
d4369790bdb1   gscloud_datadir-gateway-1          0.08%     519.6MiB / 2GiB       25.37%    416MB / 429MB     136MB / 62.1MB    49
5a935bd2e20a   gscloud_datadir-config-1           0.03%     251.9MiB / 256MiB     98.39%    806kB / 840kB     187MB / 43.9MB    29
f70a6e319dd3   gscloud_datadir-rabbitmq-1         0.36%     139.5MiB / 2GiB       6.81%     4.09MB / 3.23MB   49.4MB / 0B       69
d3a7cd8a709c   gscloud_datadir-acl-1              0.10%     660.5MiB / 2GiB       32.25%    2.75MB / 2.96MB   279MB / 68.6MB    44
9821250ceaf3   gscloud_datadir-keycloak-1         0.29%     473.6MiB / 1GiB       46.25%    784kB / 126B      127MB / 62.5MB    39
1144958106d9   gscloud_datadir-consul-1           0.97%     139.1MiB / 256MiB     54.32%    2.1GB / 1.56GB    152MB / 61.6MB    11
0cf97bb3c014   gscloud_datadir-geodatabase-1      0.00%     94.83MiB / 2GiB       4.63%     5.79MB / 3.57MB   58.8MB / 1.04MB   22
4e8775ac409a   buildx_buildkit_gscloud-builder0   0.00%     113.8MiB / 125.5GiB   0.09%     890kB / 148kB     761MB / 147MB     32

```

## Snapshot headers

```text
HTTP/2 200 
date: Sat, 19 Dec 2026 18:06:46 GMT
content-type: application/vnd.apache.parquet
content-length: 186885240700
accept-ranges: bytes
access-control-allow-origin: *
content-disposition: attachment; filename="planet-latest.osm.parquet"
etag: "ae9afe046605af577bdd47397f1ef292-5570"
last-modified: Sat, 19 Dec 2026 04:36:20 GMT
x-d1-bookmark: 000042a2-00000006-00005146-d9f986c947d1ad53c1fb4996ca2c7b90
access-control-expose-headers: X-Request-ID,X-D1-Bookmark
x-request-id: 428bcd61-9f14-4d9e-84ce-bd83c9a8e8f3
report-to: {"group":"cf-nel","max_age":604800,"endpoints":[{"url":"<CLOUDFLARE_NEL_ENDPOINT>"}]}
nel: {"report_to":"cf-nel","success_fraction":0.0,"max_age":604800}
server: cloudflare
cf-ray: a6c857cfc81935c2-EZE
alt-svc: h3=":443"; ma=86400


HTTP/2 200 
date: Sat, 19 Dec 2026 18:07:46 GMT
content-type: application/vnd.apache.parquet
content-length: 186885240700
accept-ranges: bytes
access-control-allow-origin: *
content-disposition: attachment; filename="planet-latest.osm.parquet"
etag: "ae9afe046605af577bdd47397f1ef292-5570"
last-modified: Sat, 19 Dec 2026 04:36:20 GMT
x-d1-bookmark: 000042a2-00000006-00005146-d9f986c947d1ad53c1fb4996ca2c7b90
access-control-expose-headers: X-Request-ID,X-D1-Bookmark
x-request-id: f7782736-20d9-4617-a8bb-d1791024a08d
report-to: {"group":"cf-nel","max_age":604800,"endpoints":[{"url":"<CLOUDFLARE_NEL_ENDPOINT>"}]}
nel: {"report_to":"cf-nel","success_fraction":0.0,"max_age":604800}
server: cloudflare
cf-ray: a6c859496b83de5e-EZE
alt-svc: h3=":443"; ma=86400


```
