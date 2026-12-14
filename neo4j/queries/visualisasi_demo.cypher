MATCH path=(t:Team {id:$teamId})-[:HAS_MEMBER]->(c:Candidate)-[:HAS_ASSESSMENT]->(a:Assessment {status:'owned'})-[:ABOUT_COMPETENCY]->(s:Competency)
MATCH req=(t)-[:FOR_PROJECT]->(:Project)-[:REQUIRES_COMPETENCY]->(s)
MATCH (c)-[:AVAILABLE_IN {available:true}]->(:Scenario {id:$scenarioId})
RETURN path, req
