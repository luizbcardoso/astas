"""The job kinds the worker runs, each a thin handler over `core`."""
import httpx
from sqlalchemy.orm import Session

from core.config import get_settings
from core.data import oai, webcheck
from core.data.programs import load_config, sync_programs
from core.jobs import Handler, JobContext

USER_AGENT = "ASTAS research harvester (UFN)"


def http_client() -> httpx.Client:
    return httpx.Client(timeout=90, headers={"User-Agent": USER_AGENT}, follow_redirects=True)


def harvest(context: JobContext) -> None:
    """`mode` is `incremental` (default: from the last datestamp) or `full`."""
    settings = get_settings()
    mode = context.params.get("mode", "incremental")

    def on_page(result: oai.HarvestResult) -> None:
        context.check_cancel()
        if result.complete_list_size:
            context.progress(result.received / result.complete_list_size)
        context.log("harvest.page", page=result.pages, received=result.received)

    with Session(context.engine) as session, http_client() as client:
        sync_programs(session)
        context.metric["identify"] = oai.identify(client, settings.tede_oai_url)
        result = oai.harvest(session, client, settings.tede_oai_url, settings.tede_metadata_prefix, mode, on_page)
        session.commit()
    context.metric.update(result.as_dict())
    if result.mode == "full" and result.received != result.complete_list_size:
        raise RuntimeError(f"incomplete harvest: {result.received} of {result.complete_list_size}")


def web_check(context: JobContext) -> None:
    """Each collection's OAI-PMH count against the TEDE web listing."""
    collections = [entry["collection"] for entry in load_config()]
    with Session(context.engine) as session, http_client() as client:
        report = webcheck.compare(session, client, get_settings().tede_oai_url, collections)
    context.metric["collections"] = report
    context.metric["mismatches"] = sum(entry["oai"] != entry["web"] for entry in report.values())
    context.log("web_check.done", mismatches=context.metric["mismatches"])


HANDLERS: dict[str, Handler] = {"harvest": harvest, "web_check": web_check}
