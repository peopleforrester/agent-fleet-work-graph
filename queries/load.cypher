// ABOUTME: Loads the scrubbed snapshot into Relate: each line's service, then every run and its links.
// ABOUTME: Parameters are data/snapshot.json's network lines and history lists, passed as they are.
UNWIND $lines AS line
MERGE (l:Line {name: line.platform})
WITH l, line
UNWIND line.stations AS station
MERGE (d:District {name: station})
MERGE (l)-[:SERVES]->(d);

UNWIND $rows AS r
WITH r, $destinations[r[3]] AS dest
MERGE (line:Line {name: $platforms[r[4]]})
MERGE (district:District {name: dest.station})
MERGE (outcome:Outcome {status: $statuses[r[5]]})
MERGE (kind:Kind {name: $kinds[r[6]]})
MERGE (reason:Reason {name: $reasons[r[7]]})
CREATE (run:Run {id: r[0], start: r[1], end: r[2], destination: dest.name, attempt: r[8]})
CREATE (run)-[:ON]->(line), (run)-[:TO]->(district), (run)-[:ENDED]->(outcome),
       (run)-[:STOPPED_FOR]->(reason), (run)-[:OF_KIND]->(kind);
