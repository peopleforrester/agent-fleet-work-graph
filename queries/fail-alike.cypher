// ABOUTME: Which districts fail alike? Pairs of districts ranked by the stop reasons their stalled runs share.
// ABOUTME: Overlap is shared reasons over all reasons of the pair (Jaccard), for districts with $min_runs stalls.
MATCH (district:District)<-[:TO]-(run:Run)-[:ENDED]->(outcome:Outcome)
WHERE outcome.status <> 'departed'
MATCH (run)-[:STOPPED_FOR]->(reason:Reason)
WITH district, collect(DISTINCT reason.name) AS reasons, count(run) AS stalls
WHERE stalls >= $min_runs
WITH collect({name: district.name, reasons: reasons}) AS districts
UNWIND districts AS a
UNWIND districts AS b
WITH a, b
WHERE a.name < b.name
WITH a.name AS district, b.name AS other,
     [r IN a.reasons WHERE r IN b.reasons] AS shared,
     size(a.reasons) + size([r IN b.reasons WHERE NOT r IN a.reasons]) AS together
RETURN district, other, size(shared) AS shared_reasons,
       round(1000.0 * size(shared) / together) / 1000.0 AS overlap, shared
ORDER BY overlap DESC, shared_reasons DESC, district, other
LIMIT 20
