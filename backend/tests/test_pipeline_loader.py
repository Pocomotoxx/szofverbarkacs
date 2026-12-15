from pathlib import Path

from app.services.pipeline_loader import load_and_validate_factory_config


def test_factory_pipeline_and_agents_validate() -> None:
    config_root = Path(__file__).resolve().parents[2]
    pipeline, agents = load_and_validate_factory_config(config_root)
    assert pipeline["kind"] == "FactoryPipeline"
    assert len(agents) == 6
    assert "merge-confidence-auditor" in agents


def test_every_agent_and_stage_has_hungarian_text():
    pipeline, agents = load_and_validate_factory_config(Path(__file__).resolve().parents[2])
    assert all(stage["i18n"]["hu"]["name"] for stage in pipeline["stages"])
    assert all(agent["i18n"]["hu"]["system_prompt"] for agent in agents.values())
