"""The job kinds the worker runs, each a thin handler over `core`."""
import httpx
from sqlalchemy.orm import Session

from core.config import get_settings
from core.data import oai
from core.data.programs import sync_programs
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


HANDLERS: dict[str, Handler] = {"harvest": harvest}
