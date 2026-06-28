from pathlib import Path

p = Path("/home/liksoft/refamu-prod/docker-compose.yml")
s = p.read_text()

s = s.replace(
    "image: liksoft/refamu-api:3.3.0-amu-import-fix",
    "image: liksoft/refamu-api:3.3.0-amu-import-publish-backup-fix",
)

api_line = "      - PUBLISHER_URL=http://refamu-rmq-publisher:8080\n"
if api_line in s and "      - API_KEY=${API_KEY}\n      - MASTER_PASSWORD=${MASTER_PASSWORD}\n" not in s:
    s = s.replace(api_line, api_line + "      - API_KEY=${API_KEY}\n", 1)

lines = s.splitlines()
out = []
in_publisher = False
publisher_has_api_key = False
for line in lines:
    if line.startswith("  refamu-rmq-publisher:"):
        in_publisher = True
        publisher_has_api_key = False
    elif in_publisher and line.startswith("  refamu-rmq-consumer:"):
        if not publisher_has_api_key:
            insert_at = len(out)
            for idx in range(len(out) - 1, -1, -1):
                if out[idx].strip() == "- LOG_LEVEL=${LOG_LEVEL:-INFO}":
                    insert_at = idx
                    break
            out.insert(insert_at, "      - API_KEY=${API_KEY}")
        in_publisher = False

    if in_publisher and line.strip() == "- API_KEY=${API_KEY}":
        publisher_has_api_key = True
    out.append(line)

p.write_text("\n".join(out) + "\n")
