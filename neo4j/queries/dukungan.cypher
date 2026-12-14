// Parameter teamId dan scenarioId. Penyedia berulang dihitung sekali.
MATCH (t:Team {id:$teamId})-[:FOR_PROJECT]->(p:Project)-[:REQUIRES_COMPETENCY]->(s:Competency)
MATCH (t)-[:HAS_MEMBER]->(c:Candidate)-[v:AVAILABLE_IN]->(z:Scenario {id:$scenarioId})
OPTIONAL MATCH (c)-[:HAS_ASSESSMENT]->(a:Assessment)-[:ABOUT_COMPETENCY]->(s)
WITH s,collect(DISTINCT {code:c.code,available:v.available,status:coalesce(a.status,'unknown')}) AS rows
WITH s, [x IN rows WHERE x.available AND x.status='owned' | x.code] AS providers,
        [x IN rows WHERE x.available AND x.status='unknown' | x.code] AS pending
RETURN s.id AS uri,s.name AS skill,providers,pending,size(providers) AS h,size(pending) AS u,
       size(providers)=1 AS single_provider ORDER BY skill
