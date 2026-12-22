<?xml version="1.0" encoding="UTF-8"?>
<StyledLayerDescriptor version="1.0.0"
    xmlns="http://www.opengis.net/sld"
    xmlns:ogc="http://www.opengis.net/ogc"
    xmlns:xlink="http://www.w3.org/1999/xlink"
    xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
    xsi:schemaLocation="http://www.opengis.net/sld http://schemas.opengis.net/sld/1.0.0/StyledLayerDescriptor.xsd">
  <NamedLayer>
    <Name>osm-benchmark</Name>
    <UserStyle>
      <Title>OpenPlanetData OSM benchmark</Title>
      <Abstract>Simple mixed-geometry rendering for WMS correctness and performance validation.</Abstract>
      <FeatureTypeStyle>
        <Name>relations</Name>
        <Rule>
          <Name>relations</Name>
          <ogc:Filter><ogc:PropertyIsEqualTo><ogc:PropertyName>osm_type</ogc:PropertyName><ogc:Literal>relation</ogc:Literal></ogc:PropertyIsEqualTo></ogc:Filter>
          <PolygonSymbolizer><Fill><CssParameter name="fill">#b89ad9</CssParameter><CssParameter name="fill-opacity">0.10</CssParameter></Fill><Stroke><CssParameter name="stroke">#75549a</CssParameter><CssParameter name="stroke-width">1.2</CssParameter><CssParameter name="stroke-opacity">0.85</CssParameter></Stroke></PolygonSymbolizer>
          <LineSymbolizer><Stroke><CssParameter name="stroke">#75549a</CssParameter><CssParameter name="stroke-width">1.4</CssParameter><CssParameter name="stroke-opacity">0.90</CssParameter></Stroke></LineSymbolizer>
          <PointSymbolizer><Graphic><Mark><WellKnownName>circle</WellKnownName><Fill><CssParameter name="fill">#b89ad9</CssParameter></Fill><Stroke><CssParameter name="stroke">#75549a</CssParameter></Stroke></Mark><Size>5</Size></Graphic></PointSymbolizer>
        </Rule>
      </FeatureTypeStyle>
      <FeatureTypeStyle>
        <Name>ways</Name>
        <Rule>
          <Name>ways</Name>
          <ogc:Filter><ogc:PropertyIsEqualTo><ogc:PropertyName>osm_type</ogc:PropertyName><ogc:Literal>way</ogc:Literal></ogc:PropertyIsEqualTo></ogc:Filter>
          <PolygonSymbolizer><Fill><CssParameter name="fill">#7fb6d8</CssParameter><CssParameter name="fill-opacity">0.16</CssParameter></Fill><Stroke><CssParameter name="stroke">#397da6</CssParameter><CssParameter name="stroke-width">0.8</CssParameter><CssParameter name="stroke-opacity">0.85</CssParameter></Stroke></PolygonSymbolizer>
          <LineSymbolizer><Stroke><CssParameter name="stroke">#2679ad</CssParameter><CssParameter name="stroke-width">1.3</CssParameter><CssParameter name="stroke-opacity">0.95</CssParameter></Stroke></LineSymbolizer>
          <PointSymbolizer><Graphic><Mark><WellKnownName>circle</WellKnownName><Fill><CssParameter name="fill">#7fb6d8</CssParameter></Fill><Stroke><CssParameter name="stroke">#2679ad</CssParameter></Stroke></Mark><Size>4</Size></Graphic></PointSymbolizer>
        </Rule>
      </FeatureTypeStyle>
      <FeatureTypeStyle>
        <Name>nodes</Name>
        <Rule>
          <Name>nodes</Name>
          <ogc:Filter><ogc:PropertyIsEqualTo><ogc:PropertyName>osm_type</ogc:PropertyName><ogc:Literal>node</ogc:Literal></ogc:PropertyIsEqualTo></ogc:Filter>
          <PolygonSymbolizer><Fill><CssParameter name="fill">#8bc88b</CssParameter><CssParameter name="fill-opacity">0.16</CssParameter></Fill><Stroke><CssParameter name="stroke">#3c8b4c</CssParameter><CssParameter name="stroke-width">0.7</CssParameter></Stroke></PolygonSymbolizer>
          <LineSymbolizer><Stroke><CssParameter name="stroke">#3c8b4c</CssParameter><CssParameter name="stroke-width">1.1</CssParameter></Stroke></LineSymbolizer>
          <PointSymbolizer><Graphic><Mark><WellKnownName>circle</WellKnownName><Fill><CssParameter name="fill">#58ad68</CssParameter></Fill><Stroke><CssParameter name="stroke">#246b34</CssParameter></Stroke></Mark><Size>4</Size></Graphic></PointSymbolizer>
        </Rule>
      </FeatureTypeStyle>
    </UserStyle>
  </NamedLayer>
</StyledLayerDescriptor>
