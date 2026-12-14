// Contoh projectId = "project:demo"
MATCH (:Project {id:$projectId})-[r:REQUIRES_COMPETENCY]->(s:Competency)
RETURN s.id AS uri, s.name AS competency, r.source AS source
ORDER BY uri
