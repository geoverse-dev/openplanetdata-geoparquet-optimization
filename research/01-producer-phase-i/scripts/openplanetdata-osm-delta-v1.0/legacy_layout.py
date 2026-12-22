"""Shared physical layout for OSM GeoParquet exports."""
ROW_GROUP_SIZE = 122880
# Fixed global bounds ensure comparable keys across regional extracts.
# Use bbox centers, not geometry transformations; null keys sort last.
SPATIAL_ORDER = """ST_Hilbert(
    ST_Point((bbox.xmin + bbox.xmax) / 2.0,
             (bbox.ymin + bbox.ymax) / 2.0),
    ST_Extent(ST_MakeEnvelope(-180, -90, 180, 90))
) NULLS LAST, osm_type, osm_id"""
