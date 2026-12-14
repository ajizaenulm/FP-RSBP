// Every row must have violations = 0.
MATCH (a:Assessment)
WHERE a.status IS NULL OR NOT a.status IN ['owned', 'developing', 'unknown']
WITH count(a) AS violations
RETURN 'invalid_assessment_status' AS check, violations
UNION ALL
MATCH (a:Assessment)
WITH a, COUNT { (:Candidate)-[:HAS_ASSESSMENT]->(a) } AS owners,
        COUNT { (a)-[:ABOUT_COMPETENCY]->(:Competency) } AS competencies
WHERE owners <> 1 OR competencies <> 1
WITH count(a) AS violations
RETURN 'invalid_assessment_arity' AS check, violations
UNION ALL
MATCH (c:Candidate)-[:HAS_ASSESSMENT]->(a:Assessment)-[:ABOUT_COMPETENCY]->(s:Competency)
WITH c, s, count(a) AS n WHERE n <> 1
WITH count(*) AS violations
RETURN 'duplicate_candidate_assessment' AS check, violations
UNION ALL
MATCH (t:Team)
WITH t, COUNT { (t)-[:FOR_PROJECT]->(:Project) } AS n
WHERE n <> 1
WITH count(t) AS violations
RETURN 'invalid_team_project_count' AS check, violations
UNION ALL
MATCH (t:Team)-[:FOR_PROJECT]->(p:Project)
WHERE NOT EXISTS { (p)-[:REQUIRES_COMPETENCY]->(:Competency) }
WITH count(t) AS violations
RETURN 'empty_project_requirements' AS check, violations
UNION ALL
MATCH (t:Team)
WHERE NOT EXISTS { (t)-[:HAS_MEMBER]->(:Candidate) }
WITH count(t) AS violations
RETURN 'empty_team' AS check, violations
UNION ALL
MATCH (t:Team)-[:FOR_PROJECT]->(p:Project), (t)-[:HAS_MEMBER]->(c:Candidate)
WHERE NOT EXISTS { (p)-[:ELIGIBLE_CANDIDATE]->(c) }
WITH count(*) AS violations
RETURN 'ineligible_team_member' AS check, violations
UNION ALL
MATCH (c:Candidate), (s:Scenario)
OPTIONAL MATCH (c)-[a:AVAILABLE_IN]->(s)
WITH c, s, count(a) AS n, collect(a.available) AS flags
WHERE n <> 1 OR size(flags) <> 1 OR NOT flags[0] IN [true, false]
WITH count(*) AS violations
RETURN 'missing_or_duplicate_availability' AS check, violations
UNION ALL
MATCH (a:Assessment)
WHERE coalesce(a.synthetic, false) <> true
WITH count(a) AS violations
RETURN 'unlabelled_synthetic_assessment' AS check, violations;
