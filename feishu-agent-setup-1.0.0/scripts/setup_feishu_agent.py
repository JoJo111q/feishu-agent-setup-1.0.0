#!/usr/bin/env python3
"""
飞书 Agent 自动创建脚本

用法：
    python3 setup_feishu_agent.py <agent_id> <agent_name> [group_id]

示例：
    python3 setup_feishu_agent.py coding "Coding Assistant"
    python3 setup_feishu_agent.py security "Security Assistant" oc_xxxxx
"""

import json
import os
import sys
import subprocess
from pathlib import Path

def run_cmd(cmd):
    """执行命令并返回结果"""
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return result.returncode, result.stdout, result.stderr

def create_agent(agent_id: str, agent_name: str, group_id: str = None) -> dict:
    """创建 Agent 配置"""
    
    # 1. 创建目录
    workspace_dir = Path.home() / f".openclaw/workspace-{agent_id}"
    agent_dir = Path.home() / f".openclaw/agents/{agent_id}/agent"
    
    workspace_dir.mkdir(parents=True, exist_ok=True)
    agent_dir.mkdir(parents=True, exist_ok=True)
    
    # 2. 创建 agent config.json
    agent_config = {
        "id": agent_id,
        "name": agent_name
    }
    with open(agent_dir / "config.json", "w") as f:
        json.dump(agent_config, f, indent=2, ensure_ascii=False)
    
    # 3. 读取现有配置
    config_path = Path.home() / ".openclaw/openclaw.json"
    with open(config_path, "r") as f:
        config = json.load(f)
    
    # 4. 添加 agent 到列表
    new_agent = {
        "id": agent_id,
        "name": agent_name,
        "workspace": str(workspace_dir),
        "agentDir": str(agent_dir)
    }
    config["agents"]["list"].append(new_agent)
    
    # 5. 如果提供了 group_id，添加 binding
    if group_id:
        binding = {
            "agentId": agent_id,
            "match": {
                "channel": "feishu",
                "peer": {
                    "kind": "group",
                    "id": group_id
                }
            }
        }
        # 移除旧 binding（如果存在）
        config["bindings"] = [b for b in config.get("bindings", []) if b.get("agentId") != agent_id]
        config["bindings"].append(binding)
        
        # 确保 feishu 配置正确
        if "feishu" in config.get("channels", {}):
            config["channels"]["feishu"]["groupPolicy"] = "open"
            config["channels"]["feishu"]["requireMention"] = False
    
    # 6. 保存配置
    with open(config_path, "w") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    
    # 7. 写入 agent 工作空间配置
    workspace_config = {
        "agentId": agent_id,
        "name": agent_name,
        "groupId": group_id or None,
        "channel": "feishu" if group_id else None,
        "created": subprocess.run("date -Iseconds", shell=True, capture_output=True, text=True).stdout.strip()
    }
    with open(workspace_dir / "agent.json", "w") as f:
        json.dump(workspace_config, f, indent=2, ensure_ascii=False)
    
    return {
        "status": "success",
        "workspace": str(workspace_dir),
        "agent_dir": str(agent_dir),
        "binding_added": group_id is not None
    }

def main():
    if len(sys.argv) < 3:
        print("用法: python3 setup_feishu_agent.py <agent_id> <agent_name> [group_id]")
        print("示例: python3 setup_feishu_agent.py coding 'Coding Assistant'")
        print("       python3 setup_feishu_agent.py security 'Security Assistant' oc_xxxxx")
        sys.exit(1)
    
    agent_id = sys.argv[1]
    agent_name = sys.argv[2]
    group_id = sys.argv[3] if len(sys.argv) > 3 else None
    
    print(f"创建 Agent: {agent_id} ({agent_name})")
    if group_id:
        print(f"绑定群组: {group_id}")
    
    result = create_agent(agent_id, agent_name, group_id)
    
    print(f"\n✅ Agent 创建完成！")
    print(f"   工作空间: {result['workspace']}")
    print(f"   Agent 目录: {result['agent_dir']}")
    print(f"   Binding 已添加: {result['binding_added']}")
    
    if not group_id:
        print(f"\n⚠️  请手动操作：")
        print(f"   1. 在飞书创建群组")
        print(f"   2. 添加 Robot 到群组")
        print(f"   3. 提供群组 ID")
        print(f"   4. 重新运行脚本添加 group_id")

if __name__ == "__main__":
    main()
