// Cek pengganti satu orang untuk kasus yang benar-benar kehilangan dukungan.
MATCH (t:Team {id:$teamId})-[:FOR_PROJECT]->(p:Project)-[:REQUIRES_COMPETENCY]->(s:Competency)
MATCH (t)-[:HAS_MEMBER]->(m:Candidate {code:$absentCode})-[:AVAILABLE_IN {available:true}]->(z:Scenario {id:$scenarioId})
MATCH (m)-[:HAS_ASSESSMENT]->(:Assessment {status:'owned'})-[:ABOUT_COMPETENCY]->(s)
WHERE NOT EXISTS {
  MATCH (t)-[:HAS_MEMBER]->(other:Candidate)-[:HAS_ASSESSMENT]->(:Assessment {status:'owned'})-[:ABOUT_COMPETENCY]->(s)
  WHERE other <> m AND (other)-[:AVAILABLE_IN {available:true}]->(z)
}
WITH t,p,z,collect(DISTINCT s) AS lost
MATCH (p)-[:ELIGIBLE_CANDIDATE]->(c:Candidate)-[:AVAILABLE_IN {available:true}]->(z)
WHERE NOT (t)-[:HAS_MEMBER]->(c)
MATCH (c)-[:HAS_ASSESSMENT]->(:Assessment {status:'owned'})-[:ABOUT_COMPETENCY]->(s)
WHERE s IN lost
WITH c,lost,collect(DISTINCT s) AS recovered
RETURN c.code AS code, [x IN recovered | x.id] AS recovered, [x IN lost WHERE NOT x IN recovered | x.id] AS remaining,
       CASE WHEN size(recovered)=size(lost) THEN 'full' ELSE 'partial' END AS category ORDER BY category,code
