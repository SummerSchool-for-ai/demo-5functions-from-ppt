# 文案生成路由
# 接收场景描述，生成多种风格的文案

from flask import Blueprint, request, jsonify
from services.ai_service import ai_service

copywriting_bp = Blueprint('copywriting', __name__)

# 合规约束（所有生成类 prompt 共用，从源头规避违禁词）
COMPLIANCE_RULE = (
    "【合规红线，必须严格遵守】生成的文案不得出现任何违反中国《广告法》或平台规则的用语，"
    "包括但不限于：①绝对化用语（最好、最佳、最强、第一、顶级、唯一、国家级、世界级、销量第一、遥遥领先等）；"
    "②医疗保健夸大用语（治愈、根治、100%有效、特效、抗癌、纯天然无副作用、立竿见影等）；"
    "③虚假承诺（永久、终身免费、零风险、稳赚、必赚、保证等）。"
    "请改用合规表达，例如用「广受好评」替代「全网最好」、用「众多用户选择」替代「销量第一」。"
    "注意：直接产出合规文案即可，不要在回复中复述、解释或列举这些违禁词，也不要添加“已合规化”之类的说明。"
)

# 系统提示词
SYSTEM_PROMPT = """你是一位资深文案策划师。用户会给你一个场景或产品描述，你需要：
1. 生成至少3种不同风格的文案方案
2. 每种方案标注适用场景（如社交媒体、官网、广告等）
3. 文案要有创意、有吸引力、有记忆点
4. 用Markdown格式输出，结构清晰
5. 在所有方案的最后，另起一段以「## ⭐ 最推荐」为标题，指出你最推荐的一条方案，并用一两句话说明推荐理由

""" + COMPLIANCE_RULE + """

请用中文回答。"""

# 长度档位 → 字数提示
LENGTH_HINTS = {
    "slogan": "每条文案严格控制在20字以内（仅文案本身，不含适用场景说明），必须是精炼的广告标语/Slogan",
    "short": "每条文案严格控制在50字以内（仅文案本身，不含适用场景说明），简短精炼",
    "medium": "每条控制在150字左右",
    "long": "每条控制在300字以上，内容充实详细",
}


@copywriting_bp.route('/generate', methods=['POST'])
def generate_copy():
    """
    文案生成接口
    请求体：{ "scene": "场景描述", "style": "风格(可选)", "count": 数量(可选,默认3), "length": "长度档位(可选: slogan/short/medium/long)" }
    返回：{ "success": true, "result": "生成的文案(Markdown，含「## ⭐ 最推荐」段)" }
    """
    data = request.get_json()

    if not data or 'scene' not in data:
        return jsonify({
            "success": False,
            "error": "请提供场景描述，字段名：scene"
        }), 400

    scene = data['scene'].strip()
    style = data.get('style', '')
    count = data.get('count', 3)
    length = data.get('length', '')

    if len(scene) < 5:
        return jsonify({
            "success": False,
            "error": "场景描述过短，请提供更详细的信息"
        }), 400

    # 构建用户提示词
    user_prompt = f"请为以下场景生成{count}种风格的文案：\n\n场景：{scene}"
    if style:
        user_prompt += f"\n偏好风格：{style}"
    if length in LENGTH_HINTS:
        user_prompt += f"\n篇幅要求：{LENGTH_HINTS[length]}"

    # 调用AI服务
    try:
        result = ai_service.chat(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.8,  # 较高温度，增加创意性
        )
    except Exception as e:
        return jsonify({"success": False, "error": f"AI 生成失败：{str(e)}"}), 500

    if isinstance(result, str) and result.startswith("[请求失败]"):
        return jsonify({"success": False, "error": result.split("\n")[0].strip()}), 500

    return jsonify({
        "success": True,
        "result": result
    })


@copywriting_bp.route('/variant', methods=['POST'])
def variant_copy():
    """
    生成相似变体接口：基于一条满意的文案，生成同风格的多个变体
    请求体：{ "text": "参考文案", "count": 数量(可选,默认3), "length": 长度档位(可选) }
    返回：{ "success": true, "result": "生成的变体(Markdown)" }
    """
    data = request.get_json()

    if not data or 'text' not in data:
        return jsonify({"success": False, "error": "请提供参考文案"}), 400

    reference = data['text'].strip()
    count = data.get('count', 3)
    length = data.get('length', '')

    if len(reference) < 2:
        return jsonify({"success": False, "error": "参考文案过短"}), 400

    user_prompt = (
        f"以下是一条我比较满意的文案，请保持它的整体风格、语气和卖点方向，"
        f"生成{count}个不同的变体（换一种表达，但风格一致）：\n\n"
        f"参考文案：\n{reference}"
    )
    if length in LENGTH_HINTS:
        user_prompt += f"\n\n篇幅要求：{LENGTH_HINTS[length]}"

    try:
        result = ai_service.chat(
            system_prompt="你是资深文案策划师，擅长在保持风格一致的前提下创作多样化的文案变体。请用 Markdown 格式输出，结构清晰，用中文回答。" + COMPLIANCE_RULE,
            user_prompt=user_prompt,
            temperature=0.85,  # 略高温度，增加变体多样性
        )
    except Exception as e:
        return jsonify({"success": False, "error": f"AI 生成失败：{str(e)}"}), 500

    if isinstance(result, str) and result.startswith("[请求失败]"):
        return jsonify({"success": False, "error": result.split("\n")[0].strip()}), 500

    return jsonify({
        "success": True,
        "result": result
    })


@copywriting_bp.route('/benchmark', methods=['POST'])
def benchmark_copy():
    """
    竞品对标接口：参考一段竞品文案，生成「比它更好」的文案
    请求体：{ "competitor": "竞品文案", "scene": "自己的产品/场景描述", "count": 数量(可选,默认3) }
    返回：{ "success": true, "result": "生成的文案(Markdown)" }
    """
    data = request.get_json()

    if not data or 'competitor' not in data:
        return jsonify({"success": False, "error": "请提供竞品文案，字段名：competitor"}), 400

    competitor = data['competitor'].strip()
    scene = data.get('scene', '').strip()
    count = data.get('count', 3)

    if len(competitor) < 5:
        return jsonify({"success": False, "error": "竞品文案过短，请提供更完整的内容"}), 400

    user_prompt = (
        f"这是一条竞争对手的文案，请先简要分析它的优点和不足，"
        f"然后生成{count}条「比它更出彩」的文案，要在卖点表达、记忆点或情绪感染力上超越它。\n\n"
        f"竞品文案：\n{competitor}"
    )
    if scene:
        user_prompt += f"\n\n我的产品/场景：{scene}"

    try:
        result = ai_service.chat(
            system_prompt=(
                "你是资深文案策划师，擅长竞品分析与差异化创作。"
                "请用 Markdown 输出：先用「## 竞品分析」小节点评对方文案的优劣，"
                "再用「## 我的方案」小节给出超越它的多条文案（每条标注风格/适用场景），"
                "最后用「## ⭐ 最推荐」指出最优一条并说明理由。用中文回答。" + COMPLIANCE_RULE
            ),
            user_prompt=user_prompt,
            temperature=0.8,
        )
    except Exception as e:
        return jsonify({"success": False, "error": f"AI 生成失败：{str(e)}"}), 500

    if isinstance(result, str) and result.startswith("[请求失败]"):
        return jsonify({"success": False, "error": result.split("\n")[0].strip()}), 500

    return jsonify({
        "success": True,
        "result": result
    })


@copywriting_bp.route('/rewrite', methods=['POST'])
def rewrite_copy():
    """
    文案改写接口
    请求体：{ "text": "原始文案", "style": "目标风格" }
    返回：{ "success": true, "result": "改写后的文案" }
    """
    data = request.get_json()

    if not data or 'text' not in data:
        return jsonify({"success": False, "error": "请提供原始文案"}), 400

    original = data['text'].strip()
    style = data.get('style', '更简洁有力')

    rewrite_prompt = f"""你是一位资深文案策划师。请将以下文案改写为「{style}」的风格：

原始文案：
{original}

要求：
1. 保持核心信息不变
2. 按照目标风格调整语气和表达
3. 提供改写后的完整文案
4. 简要说明改写思路"""

    try:
        result = ai_service.chat(
            system_prompt="你是资深文案策划师，擅长多种风格的文案创作。" + COMPLIANCE_RULE,
            user_prompt=rewrite_prompt,
            temperature=0.7,
        )
    except Exception as e:
        return jsonify({"success": False, "error": f"AI 改写失败：{str(e)}"}), 500

    if isinstance(result, str) and result.startswith("[请求失败]"):
        return jsonify({"success": False, "error": result.split("\n")[0].strip()}), 500

    return jsonify({
        "success": True,
        "result": result
    })


@copywriting_bp.route('/selling-points', methods=['POST'])
def selling_points():
    """
    卖点提取接口：从产品/场景描述中提炼核心营销卖点
    请求体：{ "scene": "产品/场景描述" }
    返回：{ "success": true, "result": "卖点列表(Markdown 有序列表)" }
    """
    data = request.get_json()
    if not data or 'scene' not in data:
        return jsonify({"success": False, "error": "请提供产品/场景描述，字段名：scene"}), 400

    scene = data['scene'].strip()
    if len(scene) < 5:
        return jsonify({"success": False, "error": "描述过短，请提供更完整的信息"}), 400

    user_prompt = (
        "请从以下产品/场景描述中提炼 4-6 个最有潜力的核心卖点（用于营销文案）。\n"
        "每个卖点用一句话精准概括，并简注其打动的人群/场景。只输出真正有差异化的卖点，避免空话。\n\n"
        f"描述：{scene}"
    )

    try:
        result = ai_service.chat(
            system_prompt=(
                "你是资深营销策划师，擅长挖掘产品差异化卖点。"
                "请用 Markdown 有序列表输出，每个卖点一行，格式：**卖点标题**：一句话说明（人群/场景）。用中文回答。"
            ),
            user_prompt=user_prompt,
            temperature=0.6,
        )
    except Exception as e:
        return jsonify({"success": False, "error": f"AI 提取失败：{str(e)}"}), 500

    if isinstance(result, str) and result.startswith("[请求失败]"):
        return jsonify({"success": False, "error": result.split("\n")[0].strip()}), 500

    return jsonify({"success": True, "result": result})


@copywriting_bp.route('/score', methods=['POST'])
def score_copy():
    """
    文案评分接口：多维度打分 + 优化建议
    请求体：{ "text": "文案内容", "scene": "场景(可选)" }
    返回：{ "success": true, "result": "评分+建议(Markdown)" }
    """
    data = request.get_json()
    if not data or 'text' not in data:
        return jsonify({"success": False, "error": "请提供待评分的文案"}), 400

    text = data['text'].strip()
    if len(text) < 2:
        return jsonify({"success": False, "error": "文案过短"}), 400

    scene = (data.get('scene') or '').strip()
    user_prompt = f"请对以下文案进行专业评分：\n\n文案：\n{text}\n"
    if scene:
        user_prompt += f"\n背景场景：{scene}\n"

    try:
        result = ai_service.chat(
            system_prompt=(
                "你是资深文案评审专家。请按下列维度对文案打分（每项 1-10 分），并给出总分与优化建议：\n"
                "1. **吸引力**（开头是否抓人、能否驻足）\n"
                "2. **记忆点**（是否有独特表达/金句/比喻）\n"
                "3. **合规性**（是否含违禁词/夸大承诺）\n"
                "4. **传播性**（是否易引发共鸣/分享）\n"
                "请用 Markdown 输出：先用表格列出各维度得分，再给「**总分：XX/40**」，"
                "最后用 2-3 条具体可执行的优化建议。用中文回答。" + COMPLIANCE_RULE
            ),
            user_prompt=user_prompt,
            temperature=0.5,
        )
    except Exception as e:
        return jsonify({"success": False, "error": f"AI 评分失败：{str(e)}"}), 500

    if isinstance(result, str) and result.startswith("[请求失败]"):
        return jsonify({"success": False, "error": result.split("\n")[0].strip()}), 500

    return jsonify({"success": True, "result": result})
