---
name: feishu-agent-setup
description: 自动化创建飞书 Agent 的完整流程。包括：创建 Agent 配置、创建工作空间、生成配置文件。用户手动创建飞书群组并添加 Robot 后，自动获取群组 ID 并完成 Binding 配置。触发条件："添加飞书 Agent"、"创建新的 Agent 并绑定飞书群"、"配置新的飞书 Agent"。
---

# 飞书 Agent 自动创建流程

## 流程概述

```
用户: "帮我添加一个新的飞书 Agent，名称是 xxx"
    ↓
1. 创建 Agent + 工作空间
    ↓
2. 生成配置文件（暂不包含群组 ID）
    ↓
3. 提示用户手动创建飞书群组并添加 Robot
    ↓
4. 用户提供群组 ID
    ↓
5. 写入 Binding 配置 + 重启 Gateway
    ↓
完成！
```

---

## Step 1: 创建 Agent 和工作空间

### 输入参数

| 参数 | 来源 | 示例 |
|------|------|------|
| agent_id | 用户提供（英文）| `coding`, `security`, `dev` |
| agent_name | 用户提供 | `Coding Assistant` |

### 执行命令

```bash
# 创建工作目录
mkdir -p ~/.openclaw/workspace-{agent_id}

# 创建 agent 配置目录
mkdir -p ~/.openclaw/agents/{agent_id}/agent

# 创建 agent config.json
cat > ~/.openclaw/agents/{agent_id}/agent/config.json << 'EOF'
{
  "id": "{agent_id}",
  "name": "{agent_name}"
}
EOF
```

### 验证

```bash
ls -la ~/.openclaw/workspace-{agent_id}/
ls -la ~/.openclaw/agents/{agent_id}/
```

---

## Step 2: 更新 OpenClaw 配置

### 读取现有配置

```bash
cat ~/.openclaw/openclaw.json | python3 -c "
import json, sys
d = json.load(sys.stdin)
print('current agents:', [a['id'] for a in d['agents']['list']])
print('bindings:', len(d.get('bindings', [])))
"
```

### 添加 Agent 到配置

使用 Python 脚本更新配置：

```python
import json

with open('/home/lx/.openclaw/openclaw.json', 'r') as f:
    config = json.load(f)

# 添加 agent
config['agents']['list'].append({
    "id": "{agent_id}",
    "name": "{agent_name}",
    "workspace": f"/home/lx/.openclaw/workspace-{agent_id}",
    "agentDir": f"/home/lx/.openclaw/agents/{agent_id}/agent"
})

# 注意：此时不添加 binding，等获取群组 ID 后再添加

with open('/home/lx/.openclaw/openclaw.json', 'w') as f:
    json.dump(config, f, indent=2, ensure_ascii=False)
```

### 验证

```bash
cat ~/.openclaw/openclaw.json | python3 -c "
import json, sys
d = json.load(sys.stdin)
agents = [a['id'] for a in d['agents']['list']]
print('Agents:', agents)
"
```

---

## Step 3: 提示用户操作

**告诉用户：**

```
✅ Agent 配置已创建！

请在飞书中手动操作：
1. 创建新群组，命名为 "{agent_name}"
2. 在群组中添加 Robot（选择你的 Bot）
3. 创建完成后，把群组 ID 告诉我

群组 ID 格式：oc_xxx
```

---

## Step 4: 获取用户提供的群组 ID

等待用户输入群组 ID（格式：`oc_xxxxxxxx`）

---

## Step 5: 添加 Binding 并完成配置

### 更新配置文件

```python
import json

with open('/home/lx/.openclaw/openclaw.json', 'r') as f:
    config = json.load(f)

# 添加 binding
config['bindings'].append({
    "agentId": "{agent_id}",
    "match": {
        "channel": "feishu",
        "peer": {
            "kind": "group",
            "id": "{group_id}"
        }
    }
})

# 确保 feishu groupPolicy 为 open
config['channels']['feishu']['groupPolicy'] = "open"
config['channels']['feishu']['requireMention'] = False

with open('/home/lx/.openclaw/openclaw.json', 'w') as f:
    json.dump(config, f, indent=2, ensure_ascii=False)
```

### 写入 agent 工作空间配置

```bash
cat > ~/.openclaw/workspace-{agent_id}/agent.json << 'EOF'
{
  "agentId": "{agent_id}",
  "groupId": "{group_id}",
  "channel": "feishu",
  "created": "$(date -Iseconds)"
}
EOF
```

### 验证

```bash
cat ~/.openclaw/openclaw.json | python3 -c "
import json, sys
d = json.load(sys.stdin)
for b in d.get('bindings', []):
    print(f\"{b.get('agentId')} -> {b.get('match')}\")
"
```

---

## Step 6: 重启 Gateway

```bash
openclaw gateway restart
```

### 验证

```bash
# 检查进程
ps aux | grep openclaw | grep -v grep

# 检查 sessions
openclaw sessions list
```

---

## 完整脚本

参见：`scripts/setup_feishu_agent.py`

---

## 注意事项

1. **飞书群组必须手动创建** - API 权限限制，Bot 无法自动创建群组
2. **Robot 添加需手动** - Bot 无法将自身添加到群组
3. **群组 ID 格式** - 飞书群组 ID 格式为 `oc_` 开头
4. **重启 Gateway** - 配置修改后必须重启才能生效

---

## 错误处理

| 错误 | 可能原因 | 解决方案 |
|------|---------|---------|
| Agent 已存在 | 同名 agent 已配置 | 使用新名称或删除旧配置 |
| 配置文件格式错误 | JSON 语法错误 | 用 `python3 -c "import json; json.load(open('file'))"` 检查 |
| Gateway 重启失败 | 端口占用/权限问题 | 检查日志 `openclaw logs` |
