import sys,re,urllib.parse,datetime,collections
counts=collections.Counter()
for line in sys.stdin:
    m=re.search(r'\[([^\]]+)\]\s+"GET\s+(\S+)\s+HTTP/[^"]+"\s+200\s',line)
    if not m: continue
    parsed=urllib.parse.urlsplit(m[2])
    if parsed.path!="/":continue
    q=urllib.parse.parse_qs(parsed.query)
    if q.get("utm_campaign")!=["ads202"] or q.get("ad_id")!=["120252891242410548"]:continue
    if re.search(r"facebookexternalhit|meta-externalagent|Facebot|meta-externalfetcher",line,re.I):continue
    t=datetime.datetime.strptime(m[1],"%d/%b/%Y:%H:%M:%S %z").astimezone(datetime.timezone.utc).replace(minute=0,second=0,microsecond=0)
    counts[t.isoformat()]+=1
for ts,n in sorted(counts.items()):
    print("INSERT INTO analytics_arrival_hourly(hour,campaign,ad_id,source,requests) VALUES ('"+ts+"','ads202','120252891242410548','server_backfill',"+str(n)+") ON CONFLICT(hour,campaign,ad_id,source) DO UPDATE SET requests=GREATEST(analytics_arrival_hourly.requests,EXCLUDED.requests);")
