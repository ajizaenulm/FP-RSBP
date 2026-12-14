MATCH (c:Competency {directICT:true})
WHERE toLower(c.name) CONTAINS toLower($keyword)
RETURN c.id AS uri, c.name AS name, c.skillType AS skill_type ORDER BY name
