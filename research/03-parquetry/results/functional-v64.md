# V6.4 reactor validation

[Original XML and Maven archive](../evidence/v64-functional-20261219T173428Z.zip). Totals computed from archived TEST XML files: {'tests': 9534, 'failures': 0, 'errors': 1, 'skipped': 32}

| Module | Tests | Failures | Errors | Skipped |
| --- | --- | --- | --- | --- |
| apps/par | 399 | 0 | 1 | 5 |
| integrations/parquetry-arrow | 109 | 0 | 0 | 0 |
| integrations/parquetry-avro | 325 | 0 | 0 | 1 |
| integrations/parquetry-geotools | 587 | 0 | 0 | 0 |
| integrations/parquetry-iceberg | 458 | 0 | 0 | 1 |
| integrations/parquetry-jackson | 15 | 0 | 0 | 0 |
| integrations/parquetry-stac | 73 | 0 | 0 | 0 |
| internal/parquetry-storage-it | 15 | 0 | 0 | 0 |
| internal/parquetry-testkit | 3 | 0 | 0 | 0 |
| parquetry-catalog | 353 | 0 | 0 | 0 |
| parquetry-compression | 141 | 0 | 0 | 0 |
| parquetry-core | 6115 | 0 | 0 | 25 |
| parquetry-format | 688 | 0 | 0 | 0 |
| parquetry-io | 253 | 0 | 0 | 0 |

## Failures/errors

| Class | Test | Message |
| --- | --- | --- |
| io.tileverse.parquetry.cli.cmd.ExtentFilterParityIT | parAndDuckDbSelectTheExpectedRows(String, List, Path)[9] | Invalid Input Error: Expected character: '')'' at position '14' near: 'POLYGON((0 0, 2'\|<--- |

P4.1 upstream and candidate logs are preserved in evidence. The same DuckDB WKT error occurs upstream; reactor is not green.
