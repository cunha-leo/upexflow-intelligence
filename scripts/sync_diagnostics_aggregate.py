"""One-time aggregate-only diagnostic status copy. No raw submissions or contacts."""
import json,subprocess,sys


def container(name):
    result=subprocess.run(["docker","ps","-q","--filter","name="+name],
        capture_output=True,text=True,check=True,timeout=8)
    ids=result.stdout.splitlines()
    if len(ids)!=1:raise RuntimeError("not_exactly_one_container:"+name)
    return ids[0]


def psql(container_id,db,statement):
    result=subprocess.run(["docker","exec","-i","-u","postgres",container_id,
         "psql","-X","-t","-A","-v","ON_ERROR_STOP=1","-U","postgres","-d",db],
         input=statement,capture_output=True,text=True,check=True,timeout=15)
    return result.stdout.strip()


def main(apply=False):
    source=container("projects_upexflow_products-db")
    target=container("ai-hub_intelligence-db")
    statement="""SELECT row_to_json(x) FROM (
      SELECT
        (SELECT COUNT(*)::integer FROM upex_diagnostics.submissions) AS submissions,
        (SELECT COUNT(*)::integer FROM upex_diagnostics.submissions WHERE status='pdf_ready') AS pdf_ready,
        (SELECT COUNT(*)::integer FROM upex_diagnostics.submissions WHERE status IN ('analyzed','pdf_ready')) AS analyzed,
        (SELECT COUNT(*)::integer FROM upex_diagnostics.submissions WHERE status IN ('pending','queued')) AS pending,
        (SELECT COUNT(*)::integer FROM upex_diagnostics.outbox WHERE destination='desk' AND state='accepted') AS desk_accepted,
        (SELECT COUNT(*)::integer FROM upex_diagnostics.outbox WHERE destination='email' AND state='accepted') AS email_accepted,
        (SELECT COUNT(*)::integer FROM upex_diagnostics.outbox) AS outbox_total
    ) x;"""
    payload=json.loads(psql(source,"postgres",statement))
    allowed={"submissions","pdf_ready","analyzed","pending","desk_accepted","email_accepted","outbox_total"}
    if set(payload)!=allowed or any(type(v)!=int or not 0<=v<10000000 for v in payload.values()):
        raise RuntimeError("invalid_aggregate_payload")
    print("Diagnosis aggregate read-only verified:",payload,flush=True)
    if not apply:
        print("Dry-run. No writes.",flush=True)
        return
    safe=json.dumps(payload,separators=(",",":"))
    sql="""INSERT INTO diagnostics.aggregate_snapshots (snapshot_key,summary,generated_at)
        VALUES ('global', '%s'::jsonb, NOW())
        ON CONFLICT(snapshot_key) DO UPDATE SET
        summary=EXCLUDED.summary,generated_at=EXCLUDED.generated_at;
    """ % safe
    psql(target,"intelligence",sql)
    print("Single aggregate snapshot imported; no customer data.",flush=True)


if __name__=="__main__":
    main("--apply" in sys.argv)
