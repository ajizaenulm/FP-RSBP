// Referensi klasifikasi saja, tanpa inferensi penguasaan.
MATCH (s:Competency {id:$uri})-[:BROADER]->(parent)
RETURN DISTINCT parent.id AS uri, parent.name AS name ORDER BY name
