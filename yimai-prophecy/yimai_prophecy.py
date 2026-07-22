# -*- coding: utf-8 -*-
"""
译脉·先知 (YiMai·Prophet) —— 记忆中枢 2.0 引擎
========================================================
从「记录型记忆」升级为「预知型记忆」。

核心主张：只有能预测未来发展的记忆，才是好记忆。

把神经网络的「逻辑」(而非重量) 搬进纯标准库实现：
  D1 突触图谱      -> MemoryNode + 加权关联边 + 赫布学习
  D2 激活扩散      -> 联想召回 (spreading activation)
  D3 预测前向模型  -> 转移计数 + 下一步需求预测
  D4 预测价值定价  -> 价值公式以「预测效用」为主导项
  D5 情景序列      ->  episodic 序列学习流程
  D6 固化重放      ->  离线剪枝/合并/强化
  D7 不确定性&可解释 -> 置信度 + 激活/预测路径 (白盒)

运行约束 (坚持 Coze)：仅依赖 json/math/re/time/random/collections/datetime，
无任何第三方包。既可在 Coze Python 代码节点直接粘贴运行，也可本地零依赖运行。

Coze 用法：把本文件作为代码节点，入口函数 main(args)；
  - args['action']: remember | recall | predict | observe | explain | evolve | stats
  - 跨调用状态通过 args['state'] (本引擎 to_json() 的 dict) 传入/传出
"""

import json
import math
import re
import time
import random
from collections import defaultdict, Counter
from datetime import datetime, timezone

# ---------------------------------------------------------------------------
# 参数 (可调)
# ---------------------------------------------------------------------------
HEBB_LR      = 0.30    # 赫布学习率
EDGE_DECAY   = 0.95    # 边权衰减 (固化重放)
MIN_EDGE     = 0.05    # 边权剪枝阈值
SPREAD_DECAY = 0.60    # 激活扩散衰减
SPREAD_STEPS = 2       # 扩散跳数
DEDUP_SIM    = 0.90    # 语义去重相似度阈值
CTX_WINDOW   = 6       # 当前上下文窗口长度
TRANS_DECAY  = 0.98    # 转移计数衰减
MIN_GRAPH    = 4       # 低于此节点数自动降级 1.0 余弦

# D4 价值公式权重 (BETA 主导：预测效用)
ALPHA = 0.20   # 历史效用
BETA  = 0.45   # 预测效用 (主导项)
GAMMA = 0.20   # 网络中心性
DELTA = 0.10   # 近期奖励
EPS   = 0.05   # 存储成本

REC_TAU = 86400.0 * 7.0   # 时效半衰期 (7 天)
STOP = set(("的 了 和 是 在 我 你 他 她 它 们 这 那 有 就 不 也 都 一个 上 下 中 与 及 或 "
            "把 被 给 对 从 到 等 用 将 要 会 能 可以 通过 根据 按照 关于 进行 以及 "
            "a an the of to and or in on for with is are be").split())


# ---------------------------------------------------------------------------
# 编码层 (继承 1.0 的 TF + 余弦)
# ---------------------------------------------------------------------------
def tokenize(text):
    text = (text or "").lower()
    toks = re.findall(r"[a-z0-9_]+", text)
    cjk = re.findall(r"[一-鿿]+", text)
    for w in cjk:
        for i in range(len(w)):
            toks.append(w[i])
            if i + 1 < len(w):
                toks.append(w[i:i + 2])
    return [t for t in toks if t not in STOP]


def tf_vector(tokens):
    c = Counter(tokens)
    n = sum(c.values()) or 1
    return {k: v / n for k, v in c.items()}


def cosine(a, b):
    if not a or not b:
        return 0.0
    common = set(a) & set(b)
    if not common:
        return 0.0
    num = sum(a[k] * b[k] for k in common)
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    if na == 0 or nb == 0:
        return 0.0
    return num / (na * nb)


def _now():
    return time.time()


def _clamp01(x):
    return 0.0 if x < 0 else (1.0 if x > 1 else x)


# ---------------------------------------------------------------------------
# 引擎
# ---------------------------------------------------------------------------
class ProphecyEngine:
    def __init__(self):
        self.memories = {}      # mid -> dict(文本/类型/向量/边/预测价值...)
        self.transitions = {}   # src_mid -> {dst_mid: count}  (D3 前向模型)
        self.episodes = []      # 情景序列 (D5)
        self.context = []       # 当前上下文窗口 (最近 mids)
        self.stats = {"preds": 0, "hits": 0, "remembers": 0, "evolutions": 0}
        self._seq = 0
        self._last_pred = None  # 最近一次 predict 的 Top-K 集合 (用于命中核算)
        self._cur_episode = []
        # —— 进化引擎·元认知调控 ——
        self.explore = 0.0      # 探索度 [0,1]：越高预测越"广谱"，越低越"利用当前步"
        self.meta_hits = []     # 近期命中记录(0/1)滚动窗口，用于自适应调参
        self._snapshot = None   # 固化重放前的记忆快照 (约束契约：可回滚)
        # —— 进化引擎·概念抽象 (D8)：角色级转移，支撑冷启动泛化 ——
        self.role_trans = {}    # role_a -> {role_b: count}  (跨主题归纳的通用规律)
        self.role_index = {}    # role -> 代表节点 id  (角色->具体记忆的映射)

    # ---- ID ----
    def _new_id(self):
        self._seq += 1
        return "m%d" % self._seq

    # ---- D1 突触图谱：写入 + 建边 + 赫布学习 ----
    def remember(self, text, mtype="fact", ctx=None):
        """写入一条记忆：TF 编码 + 语义去重(合并相似项) + 与 ctx 共现建加权边(赫布学习)。返回记忆 id。"""
        vec = tf_vector(tokenize(text))
        # 语义去重：相似则合并而非新建
        best, best_sim = None, 0.0
        for mid, m in self.memories.items():
            s = cosine(vec, m["vec"])
            if s > best_sim:
                best, best_sim = mid, s
        if best is not None and best_sim > DEDUP_SIM:
            m = self.memories[best]
            m["text"] = text
            m["vec"] = vec
            m["use_count"] += 1
            m["last_used"] = _now()
            self.role_index[self._role(text)] = best   # 概念抽象：更新角色代表节点
            self._wire(best, ctx)
            return best
        mid = self._new_id()
        self.memories[mid] = {
            "id": mid,
            "text": text,
            "type": mtype,
            "vec": vec,
            "created": _now(),
            "last_used": _now(),
            "use_count": 1,
            "feedback": 0.0,
            "edges": {},           # 邻接 -> 权重 (突触)
            "predictive_value": 0.0,
            "hit_count": 0,        # 被成功预测的次数
            "predict_count": 0,    # 进入预测 Top-K 的次数
        }
        self.role_index[self._role(text)] = mid      # 概念抽象：登记角色代表节点
        self._wire(mid, ctx)
        self.stats["remembers"] += 1
        return mid

    @staticmethod
    def _role(text):
        """概念抽象·角色抽取：取文本前 4 字作为粗略类别键（跨主题稳定，如『新建翻』『提取核』）。"""
        return (text or "")[:4]

    def _wire(self, mid, ctx):
        """共现即建边：一起出现的记忆，其突触加权 (fire together, wire together)"""
        if not ctx:
            return
        for a in ctx:
            if a == mid or a not in self.memories:
                continue
            w = self.memories[mid]["edges"].get(a, 0.0)
            self.memories[mid]["edges"][a] = min(1.0, w + HEBB_LR * (1 - w))
            w2 = self.memories[a]["edges"].get(mid, 0.0)
            self.memories[a]["edges"][mid] = min(1.0, w2 + HEBB_LR * (1 - w2))

    # ---- D2 激活扩散召回 ----
    def recall(self, query, k=5):
        """联想召回：以相似种子做有界 2 跳激活扩散，返回含 via_edges 的候选；网络<MIN_GRAPH 自动降级 1.0 余弦。"""
        qvec = tf_vector(tokenize(query))
        # 降级：网络过小则退化为 1.0 余弦 Top-K
        if len(self.memories) < MIN_GRAPH:
            ranked = sorted(
                self.memories.items(),
                key=lambda kv: cosine(qvec, kv[1]["vec"]),
                reverse=True,
            )[:k]
            return [self._pack_recall(m, 0.0, 0.0, []) for mid, m in ranked]

        # 种子：与查询最相似的若干节点
        sims = [(mid, cosine(qvec, m["vec"])) for mid, m in self.memories.items()]
        sims = [(mid, s) for mid, s in sims if s > 0.05]
        if not sims:
            sims = [(mid, 0.05) for mid, _ in
                    sorted(self.memories.items(), key=lambda kv: -kv[1]["use_count"])[:3]]
        seeds = [mid for mid, _ in sorted(sims, key=lambda x: -x[1])[:3]]

        # 扩散
        act = {s: 1.0 for s in seeds}
        for _ in range(SPREAD_STEPS):
            new = dict(act)
            for nid, a in act.items():
                for nb, w in self.memories[nid]["edges"].items():
                    contrib = a * w * SPREAD_DECAY
                    if contrib > 0.01:
                        new[nb] = max(new.get(nb, 0.0), contrib)
            act = new

        # 排序：激活 × (0.3 + 0.7*预测价值)
        scored = []
        for mid, a in act.items():
            m = self.memories[mid]
            score = a * (0.3 + 0.7 * m["predictive_value"])
            via = [(nb, round(w, 3)) for nb, w in m["edges"].items() if nb in act]
            scored.append((mid, score, a, via))
        scored.sort(key=lambda x: -x[1])
        out = []
        for mid, score, a, via in scored[:k]:
            out.append(self._pack_recall(self.memories[mid], score, a, via))
        return out

    def _pack_recall(self, m, score, act, via):
        return {
            "id": m["id"],
            "text": m["text"],
            "type": m["type"],
            "score": round(score, 4),
            "activation": round(act, 4),
            "via_edges": via,        # 可解释：由哪些邻居点亮
        }

    # ---- D3 预测前向模型 + D7 不确定性 ----
    def predict(self, k=3):
        """预测下一步需求：以当前上下文为激活集，沿一阶马尔可夫转移推出 Top-K，并给出 prob/path/confidence/uncertainty(熵)。"""
        # 激活集 = 当前上下文 (按近期度加权)
        act = {}
        n = len(self.context)
        exp = 2.0 - self.explore               # 元认知：探索度高时降低幂次->更广利用上下文
        for i, mid in enumerate(self.context):
            if mid in self.memories:
                w = ((i + 1) / n) ** exp        # 近期加权：当前步主导预测
                act[mid] = max(act.get(mid, 0.0), w)
        # 汇总：把每个上下文节点的转移概率按激活权重累加 (特定转移)
        score = defaultdict(float)
        path = defaultdict(list)
        for a, aw in act.items():
            trans = self.transitions.get(a, {})
            tot = sum(trans.values()) or 1.0
            for dst, c in trans.items():
                p = c / tot
                score[dst] += aw * p
                path[dst].append([a, round(p, 3)])
            # D8 概念抽象回退：当具体转移稀疏(冷启动)，用角色级规律补位
            if tot <= 1.0:
                ra = self._role(self.memories[a]["text"])
                rtrans = self.role_trans.get(ra, {})
                rtot = sum(rtrans.values()) or 1.0
                for rb, c in rtrans.items():
                    tgt = self.role_index.get(rb)
                    if tgt and tgt in self.memories:
                        rp = c / rtot
                        # 角色规律以较低权重注入，避免覆盖已有强信号
                        score[tgt] += aw * rp * 0.5
                        path[tgt].append([a + "(role)", round(rp, 3)])
        Z = sum(score.values()) or 1.0
        for d in score:
            score[d] /= Z
        ranked = sorted(score.items(), key=lambda x: -x[1])
        topk = [d for d, _ in ranked[:k]]
        if topk:
            self.stats["preds"] += 1
            self._last_pred = set(topk)
        else:
            self._last_pred = None
        # 命中预测计数 + 预测效用积累
        for d in topk:
            self.memories[d]["predict_count"] += 1

        # D7 不确定性：整体分布熵
        probs = [s for _, s in ranked[: max(k, 1)]]
        entropy = -sum(p * math.log(p + 1e-9) for p in probs) if probs else 0.0
        out = []
        for mid, p in ranked[:k]:
            m = self.memories.get(mid)
            if not m:
                continue
            out.append({
                "id": mid,
                "text": m["text"],
                "prob": round(p, 4),
                "path": path[mid],     # 可解释：由哪些上下文节点经何种转移推出
            })
        return {
            "predictions": out,
            "confidence": round(out[0]["prob"], 4) if out else 0.0,
            "uncertainty": round(entropy, 4),
        }

    # ---- observe：记住真实下一步 + 更新转移 + 命中核算 ----
    def observe(self, text, mtype="fact"):
        """记录「此刻发生的下一步」：写入记忆 + 由紧邻前驱建转移边 + 用上一次预测做命中核算(驱动元认知)。"""
        mid = self.remember(text, mtype, ctx=self.context)
        # D3 转移计数：仅由「紧邻前驱」建立一阶马尔可夫边 (避免整窗噪声)
        if self.context:
            prev = self.context[-1]
            if prev in self.memories:
                self.transitions.setdefault(prev, defaultdict(int))[mid] += 1
                # D8 概念抽象：同时记录角色级转移（跨主题归纳的通用规律）
                ra, rb = self._role(self.memories[prev]["text"]), self._role(self.memories[mid]["text"])
                if ra and rb:
                    self.role_trans.setdefault(ra, defaultdict(int))[rb] += 1
        # 命中核算 (元认知滚动窗口：记录本次预测是否命中)
        if self._last_pred is not None:
            hit = mid in self._last_pred
            self.stats["hits"] += 1 if hit else 0
            if hit:
                self.memories[mid]["hit_count"] += 1
            self.meta_hits.append(1 if hit else 0)
            if len(self.meta_hits) > 200:
                self.meta_hits.pop(0)
            self._last_pred = None
        # 情景序列
        self._cur_episode.append(mid)
        # 更新上下文窗口
        self.context.append(mid)
        if len(self.context) > CTX_WINDOW:
            self.context.pop(0)
        return mid

    def end_episode(self):
        if self._cur_episode:
            self.episodes.append(list(self._cur_episode))
        self._cur_episode = []

    # ---- D4 预测价值定价 ----
    def _recompute_values(self):
        # 历史效用归一参考
        max_uc = max((m["use_count"] for m in self.memories.values()), default=1)
        max_hc = max((m["hit_count"] for m in self.memories.values()), default=1)
        now = _now()
        for mid, m in self.memories.items():
            # 历史效用 U_past
            u_freq = m["use_count"] / (m["use_count"] + 5)
            dt = now - m["last_used"]
            u_rec = math.exp(-dt / REC_TAU)
            u_fb = _clamp01((m["feedback"] + 1.0) / 2.0)
            u_past = 0.5 * u_freq + 0.3 * u_rec + 0.2 * u_fb
            # 预测效用 U_pred (主导项)
            hr = (m["hit_count"] / m["predict_count"]) if m["predict_count"] > 0 else 0.0
            # 出边强度：指向高价值未来的能力
            out_str = 0.0
            trans = self.transitions.get(mid, {})
            if trans:
                tot = sum(trans.values())
                out_str = min(1.0, tot / (tot + 10.0))
            u_pred = 0.6 * hr + 0.4 * out_str
            # 网络中心性 C_graph
            c_graph = min(1.0, sum(m["edges"].values()) / 5.0)
            # 近期奖励 R
            r = u_fb
            # 存储成本 Cost
            cost = math.log(1 + len(self.memories)) / 20.0
            V = (ALPHA * u_past + BETA * u_pred + GAMMA * c_graph
                 + DELTA * r - EPS * cost)
            m["predictive_value"] = _clamp01(max(0.0, V))

    # ---- D6 固化重放 ----
    def consolidate(self, prune=False):
        # 0. 约束契约：固化前对记忆做快照，支持回滚 (防止误删噪声节点)
        self._snapshot = {mid: dict(m) for mid, m in self.memories.items()}
        # 1. 边衰减 + 剪枝
        for mid, m in self.memories.items():
            for nb, w in list(m["edges"].items()):
                nw = w * EDGE_DECAY
                if nw < MIN_EDGE or nb not in self.memories:
                    del m["edges"][nb]
                else:
                    m["edges"][nb] = nw
        # 2. 转移计数衰减
        for a, d in self.transitions.items():
            for dst, c in list(d.items()):
                d[dst] = c * TRANS_DECAY
                if d[dst] < 0.5:
                    del d[dst]
        # 3. 重算预测价值
        self._recompute_values()
        # 4. (可选) 压缩零预测价值噪声节点
        removed = 0
        if prune:
            for mid in list(self.memories.keys()):
                m = self.memories[mid]
                if (m["predictive_value"] < 0.08 and m["use_count"] <= 1
                        and mid not in self.context):
                    # 清理引用
                    for other in self.memories.values():
                        other["edges"].pop(mid, None)
                    self.transitions.pop(mid, None)
                    for d in self.transitions.values():
                        d.pop(mid, None)
                    del self.memories[mid]
                    removed += 1
        # 5. 元认知调控：用近期命中率自适应探索/利用
        recent = self.meta_hits[-50:]
        hr = (sum(recent) / len(recent)) if recent else 0.5
        # 命中率低 -> 提高探索度(预测更广谱)；命中率高 -> 保持利用(聚焦当前步)
        self.explore = _clamp01(max(0.0, (0.6 - hr) * 2.0))
        self.stats["evolutions"] += 1
        return {"pruned": removed, "nodes": len(self.memories),
                "edges": sum(len(m["edges"]) for m in self.memories.values()),
                "explore": round(self.explore, 3),
                "recent_hit_rate": round(hr, 3)}

    def restore(self):
        """约束契约·回滚：用固化重放前的快照恢复记忆，撤销误删。"""
        if not self._snapshot:
            return {"ok": False, "reason": "no snapshot"}
        self.memories = {mid: dict(m) for mid, m in self._snapshot.items()}
        self._snapshot = None
        return {"ok": True, "nodes": len(self.memories)}

    # ---- 进化引擎·感知器：成功/失败信号进入预测价值 ----
    def reward(self, mid, score):
        """反馈一条记忆的好坏（score∈[-1,1]），以 EMA 写入 feedback 并重算其预测价值。"""
        m = self.memories.get(mid)
        if not m:
            return False
        s = max(-1.0, min(1.0, float(score)))
        m["feedback"] = 0.7 * m["feedback"] + 0.3 * s
        self._recompute_values()
        return True

    # ---- D7 可解释：回放某记忆的来龙去脉 ----
    def explain(self, mid):
        """白盒回放：返回某记忆的预测价值、命中率、出边与转移目标，便于审计「为什么这条记忆重要」。"""
        m = self.memories.get(mid)
        if not m:
            return {"error": "unknown id"}
        return {
            "id": mid,
            "text": m["text"],
            "type": m["type"],
            "predictive_value": round(m["predictive_value"], 4),
            "hit_rate": round(m["hit_count"] / m["predict_count"], 3)
            if m["predict_count"] else 0.0,
            "out_edges": [(nb, round(w, 3)) for nb, w in m["edges"].items()],
            "predicts_to": dict(self.transitions.get(mid, {})),
        }

    # ---- 指标 ----
    def hit_rate(self):
        """累计预测命中率 = 命中数 / 预测次数。"""
        return (self.stats["hits"] / self.stats["preds"]) if self.stats["preds"] else 0.0

    def stats_view(self):
        """聚合指标：节点/边/情景数、按类型分布、预测命中率、平均预测价值、累计写入数。"""
        self._recompute_values()
        avg_v = (sum(m["predictive_value"] for m in self.memories.values())
                 / len(self.memories)) if self.memories else 0.0
        by_type = Counter(m["type"] for m in self.memories.values())
        return {
            "nodes": len(self.memories),
            "edges": sum(len(m["edges"]) for m in self.memories.values()),
            "episodes": len(self.episodes),
            "by_type": dict(by_type),
            "predict_hit_rate": round(self.hit_rate(), 4),
            "predict_calls": self.stats["preds"],
            "avg_predictive_value": round(avg_v, 4),
            "remembers": self.stats["remembers"],
        }

    # ---- 序列化 (Coze 状态跨调用) ----
    def to_json(self):
        return {
            "memories": self.memories,
            "transitions": {a: dict(d) for a, d in self.transitions.items()},
            "episodes": self.episodes,
            "context": self.context,
            "stats": self.stats,
            "seq": self._seq,
            "explore": self.explore,
            "meta_hits": self.meta_hits[-200:],
            "snapshot": self._snapshot,
            "role_trans": {a: dict(d) for a, d in self.role_trans.items()},
            "role_index": self.role_index,
        }

    @classmethod
    def from_json(cls, data):
        e = cls()
        if not data:
            return e
        e.memories = data.get("memories", {})
        e.transitions = {a: defaultdict(int, d) for a, d in data.get("transitions", {}).items()}
        e.episodes = data.get("episodes", [])
        e.context = data.get("context", [])
        e.stats = data.get("stats", {"preds": 0, "hits": 0, "remembers": 0, "evolutions": 0})
        e._seq = data.get("seq", 0)
        e.explore = data.get("explore", 0.0)
        e.meta_hits = data.get("meta_hits", [])
        e._snapshot = data.get("snapshot")
        e.role_trans = {a: defaultdict(int, d) for a, d in data.get("role_trans", {}).items()}
        e.role_index = data.get("role_index", {})
        return e


# ---------------------------------------------------------------------------
# Coze 入口
# ---------------------------------------------------------------------------
def main(args):
    """Coze 入口：根据 args['action'] 路由到引擎方法，返回结果 dict。

    动作：remember / observe / recall / predict / explain / evolve(consolidate) /
          reward / restore / end_episode / stats。
    跨调用状态经 args['state'] 传入、结果中的 'state' 字段传出（Coze 无状态，需自行持久化）。
    """
    args = args or {}
    action = (args.get("action") or "").lower()
    try:
        engine = ProphecyEngine.from_json(args.get("state"))
        if action == "remember":
            mid = engine.remember(args.get("text", ""), args.get("type", "fact"),
                                  ctx=args.get("ctx"))
            result = {"id": mid, "ok": True}
        elif action == "observe":
            mid = engine.observe(args.get("text", ""), args.get("type", "fact"))
            result = {"id": mid, "ok": True}
        elif action == "recall":
            result = {"results": engine.recall(args.get("text", ""), int(args.get("k", 5)))}
        elif action == "predict":
            result = engine.predict(int(args.get("k", 3)))
        elif action == "explain":
            result = engine.explain(args.get("id", ""))
        elif action in ("evolve", "consolidate"):
            result = engine.consolidate(prune=bool(args.get("prune", False)))
        elif action == "reward":
            ok = engine.reward(args.get("id", ""), float(args.get("score", 0.0)))
            result = {"ok": ok}
        elif action == "restore":
            result = engine.restore()
        elif action == "end_episode":
            engine.end_episode()
            result = {"ok": True}
        elif action == "stats":
            result = engine.stats_view()
        else:
            result = {"ok": False, "error": "unknown action: %s" % action}
    except Exception as e:
        return {"ok": False, "error": str(e)}
    if isinstance(result, dict) and result.get("ok") is not False:
        result["state"] = engine.to_json()
    return result


# ---------------------------------------------------------------------------
# 本地/演示入口 (证明预测有效)
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    random.seed(7)
    eng = ProphecyEngine()

    # 构造一个翻译项目的重复工作流：每篇文档都遵循
    #   [建项目] -> [提取术语] -> [风格对齐] -> [分段翻译] -> [质检] -> [导出] -> (下一项目)
    # 步骤 2-6 文本在跨项目中保持一致 (去重为共享节点)，仅项目名随主题变化，
    # 这样可干净验证「给定当前步，预测下一步」的命中率。
    generic = [
        ("新建翻译项目：%s", "instruction"),     # %s=主题，随项目变化
        ("提取核心术语表并锁定", "fact"),
        ("对齐术语风格：正式技术中性", "preference"),
        ("按章节分段翻译", "fact"),
        ("质检术语与风格一致性", "instruction"),
        ("导出中英双语交付物", "instruction"),
    ]
    topics = ["新能源汽车白皮书", "医疗器械说明书", "金融科技年报", "工业软件手册",
              "生物医药指南", "半导体技术文档", "储能系统规范", "智能驾驶标准"]
    for _ in range(8):                     # 多轮重复，让转移规律稳定
        for t in topics:
            eng.end_episode()
            for tpl, tp in generic:
                text = tpl % t if "%s" in tpl else tpl
                eng.predict(k=3)           # 先预测「下一步」(上下文止于当前步之前)
                eng.observe(text, tp)      # 再揭示当前步，并据命中核算预测质量

    print("=== 预测命中率 (Hit@3)：预测项在随后被实际观察到的比例 ===")
    print("predict calls :", eng.stats_view()["predict_calls"])
    print("hit rate      :", round(eng.hit_rate(), 3))
    print("\n=== 固化重放前 stats ===")
    print(json.dumps(eng.stats_view(), ensure_ascii=False, indent=2))

    # 复盘一个已训练项目，验证「observe 项目名 -> 预测下一步=提取术语」
    print("\n=== 已知项目复盘：observe 项目名后预测下一步 ===")
    eng.observe("新建翻译项目：新能源汽车白皮书", "instruction")
    p = eng.predict(k=3)
    print("当前上下文:", [eng.memories[m]["text"][:16] for m in eng.context])
    print("预测 Top-3:")
    for x in p["predictions"]:
        print("  -", round(x["prob"], 3), x["text"][:22], "| path:", x["path"])

    # 概念抽象 (D8) 冷启动验证：一个从未出现过的全新项目主题，也应泛化预测出「提取术语」
    print("\n=== 概念抽象·冷启动：全新主题项目名 -> 泛化预测 ===")
    eng.observe("新建翻译项目：量子计算综述", "instruction")   # 角色『新建翻』命中通用规律
    p2 = eng.predict(k=3)
    print("预测 Top-3:")
    for x in p2["predictions"]:
        print("  -", round(x["prob"], 3), x["text"][:22], "| path:", x["path"])

    # 固化重放 (含元认知调控 + 约束契约快照)
    cons = eng.consolidate(prune=True)
    print("\n=== 固化重放 (prune) ===")
    print(json.dumps(cons, ensure_ascii=False, indent=2))
    print("explore (探索度, 元认知自调):", round(eng.explore, 3))
    print("\n=== 最终 stats ===")
    print(json.dumps(eng.stats_view(), ensure_ascii=False, indent=2))

    # 进化引擎·感知器：对一条记忆给正反馈，验证其预测价值上升
    print("\n=== reward 反馈机制验证 ===")
    target = eng.context[-1]
    before = eng.memories[target]["predictive_value"]
    eng.reward(target, 1.0)
    after = eng.memories[target]["predictive_value"]
    print("反馈前预测价值:", round(before, 4), "-> 反馈+1.0后:", round(after, 4),
          "| 上升" if after >= before else "| 下降")

    # 约束契约·回滚验证
    print("\n=== restore 回滚验证 ===")
    r = eng.restore()
    print(json.dumps(r, ensure_ascii=False))

    # 降级验证：单节点也应出结果 (复杂场景异常兜底)
    e2 = ProphecyEngine()
    e2.remember("孤立记忆：会议室在3楼", "fact")
    print("\n=== 降级 (小网络) recall ===")
    print(json.dumps(e2.recall("会议室在哪", k=3), ensure_ascii=False, indent=2))
