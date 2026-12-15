// ABOUTME: If one line hits its usage limit, which districts lose all service?
// ABOUTME: The districts $line serves that no other line serves, with the runs each had and on that line.
MATCH (gone:Line {name: $line})-[:SERVES]->(district:District)
WHERE NOT EXISTS { MATCH (other:Line)-[:SERVES]->(district) WHERE other <> gone }
MATCH (run:Run)-[:TO]->(district)
OPTIONAL MATCH (run)-[on:ON]->(gone)
RETURN district.name AS district, count(run) AS runs, count(on) AS runs_on_line
ORDER BY runs DESC, district
