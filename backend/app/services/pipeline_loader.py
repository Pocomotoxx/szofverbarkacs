import json
from pathlib import Path

import jsonschema
import yaml


def load_and_validate_factory_config(config_root: Path) -> tuple[dict, dict[str, dict]]:
    """Load and schema-validate .factory/pipeline.yaml and all .factory/agents/*.yaml."""
    factory_dir = config_root / ".factory"
    pipe_schema = json.loads((factory_dir / "schemas/pipeline.schema.json").read_text("utf-8"))
    agent_schema = json.loads((factory_dir / "schemas/agent-spec.schema.json").read_text("utf-8"))

    pipeline = yaml.safe_load((factory_dir / "pipeline.yaml").read_text("utf-8"))
    jsonschema.validate(pipeline, pipe_schema)

    if pipeline["models"]["auditor"]["model"] == pipeline["models"]["implementer"]["model"]:
        raise ValueError("Auditor model must differ from implementer model")

    agents: dict[str, dict] = {}
    for agent_path in sorted((factory_dir / "agents").glob("*.yaml")):
        spec = yaml.safe_load(agent_path.read_text("utf-8"))
        jsonschema.validate(spec, agent_schema)
        agents[spec["id"]] = spec

    return pipeline, agents
