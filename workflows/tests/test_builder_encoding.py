import json
from unittest.mock import AsyncMock

import aiofiles
import pytest

from workflow_use.builder.service import BuilderService
from workflow_use.schema.views import WorkflowDefinitionSchema


@pytest.mark.asyncio
async def test_builder_uses_utf8_encoding_for_json_paths(monkeypatch, tmp_path):
	original_open = aiofiles.open

	def open_with_strict_default(file, mode='r', *args, **kwargs):
		if 'b' not in mode and kwargs.get('encoding') is None:
			kwargs['encoding'] = 'ascii'
		return original_open(file, mode, *args, **kwargs)

	monkeypatch.setattr(aiofiles, 'open', open_with_strict_default)

	workflow = WorkflowDefinitionSchema(
		name='测试工作流',
		description='UTF-8 workflow café 🎉',
		version='1.0',
		steps=[{'type': 'extract_page_content', 'goal': '提取内容'}],
		input_schema=[],
	)

	service = object.__new__(BuilderService)
	service.build_workflow = AsyncMock(side_effect=lambda schema, _goal: schema)

	json_path = tmp_path / 'workflow.json'
	await service.save_workflow_to_path(workflow, json_path)

	raw_text = json_path.read_text(encoding='utf-8')
	assert '测试工作流' in raw_text
	assert json.loads(raw_text)['description'] == 'UTF-8 workflow café 🎉'

	rebuilt = await service.build_workflow_from_path(json_path, '提取内容')
	assert rebuilt.name == '测试工作流'
	assert rebuilt.description == 'UTF-8 workflow café 🎉'
