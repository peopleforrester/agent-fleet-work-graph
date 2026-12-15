// ABOUTME: Where do runs stall, and of what kind? District to run to stop reason and kind, three hops.
// ABOUTME: Every run that did not depart, grouped by district, reason and kind, the largest first.
MATCH (district:District)<-[:TO]-(run:Run)-[:ENDED]->(outcome:Outcome)
WHERE outcome.status <> 'departed'
MATCH (run)-[:STOPPED_FOR]->(reason:Reason), (run)-[:OF_KIND]->(kind:Kind)
RETURN district.name AS district, reason.name AS reason, kind.name AS kind, count(run) AS runs
ORDER BY runs DESC, district, reason, kind
LIMIT 20
