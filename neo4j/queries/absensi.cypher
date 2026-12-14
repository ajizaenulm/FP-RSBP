// Simulasi hanya-baca. Hanya penyedia aktif untuk kebutuhan tim ini.
MATCH (t:Team {id:$teamId})-[:FOR_PROJECT]->(:Project)-[:REQUIRES_COMPETENCY]->(s:Competency)
MATCH (t)-[:HAS_MEMBER]->(:Candidate {code:$absentCode})-[:AVAILABLE_IN {available:true}]->(z:Scenario {id:$scenarioId})
OPTIONAL MATCH (t)-[:HAS_MEMBER]->(c:Candidate)-[:HAS_ASSESSMENT]->(:Assessment {status:'owned'})-[:ABOUT_COMPETENCY]->(s)
WHERE (c)-[:AVAILABLE_IN {available:true}]->(z)
WITH s, collect(DISTINCT c.code) AS initial
WITH s, initial, [c IN initial WHERE c <> $absentCode] AS remaining
RETURN s.id AS uri, s.name AS skill, initial, remaining,
       size(initial)>0 AND size(remaining)=0 AS lost ORDER BY uri
