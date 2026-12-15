// ABOUTME: How do a district's runs reach merged? Its runs from destination to outcome and stop reason.
// ABOUTME: The snapshot has no issue key, so a district ($district, a repo group) is the finest trace.
MATCH (district:District {name: $district})<-[:TO]-(run:Run)-[:ENDED]->(outcome:Outcome)
MATCH (run)-[:STOPPED_FOR]->(reason:Reason)
RETURN run.destination AS destination, outcome.status AS outcome, reason.name AS reason,
       count(run) AS runs, max(run.attempt) AS most_attempts,
       percentileDisc(run.end - run.start, 0.5) AS median_seconds
ORDER BY destination, runs DESC, outcome, reason
