import streamlit as st
import pandas as pd
import re
import itertools
from collections import Counter
import io

# ==================== 页面设置 ====================
st.set_page_config(page_title="3D 智能预测", page_icon="🎯", layout="wide")
st.title("🎯 3D 3+1 定位法 (终极容错完全体)")
st.caption("V60.0 | 和值同尾智能扩展 | 全量算法 + 多组双飞 + 杀两码 + 回测 + 复盘")

# ==================== 程序默认数据 ====================
DEFAULT_B = [1, 4, 7, 2, 9, 3, 6, 0, 8, 5, 1, 4, 7, 2, 9, 3, 6, 0, 8, 5,
             2, 9, 6, 3, 0, 7, 4, 1, 8, 5]
DEFAULT_S = [3, 8, 0, 5, 2, 7, 1, 9, 4, 6, 3, 8, 0, 5, 2, 7, 1, 9, 4, 6,
             8, 3, 7, 2, 9, 1, 4, 0, 5, 6]
DEFAULT_G = [7, 2, 5, 9, 1, 8, 3, 6, 0, 4, 7, 2, 5, 9, 1, 8, 3, 6, 0, 4,
             6, 1, 4, 8, 2, 3, 9, 7, 0, 5]

# ==================== 核心算法区 ====================
def sister_numbers(n): return [(n - 1) % 10, (n + 1) % 10]
def cousin_numbers(n): return [(n - 2) % 10, (n + 2) % 10]

def same_road(n):
    road_0 = [0, 3, 6, 9]; road_1 = [1, 4, 7]; road_2 = [2, 5, 8]
    if n in road_0: return road_0
    if n in road_1: return road_1
    if n in road_2: return road_2
    return [n]

def next_number_history(series, target):
    return [series[i + 1] for i in range(len(series) - 1) if series[i] == target]

def parallelogram_position(series):
    if len(series) < 3: return None, []
    A = series[-1]; edges = sister_numbers(A); best = None
    for B in edges:
        hist_next = next_number_history(series[:-1], B)
        if not hist_next: continue
        C = hist_next[-1]; diff = (C - B) % 10; X = (A + diff) % 10
        if best is None or abs(diff) <= abs((best[2] - best[1]) % 10):
            best = (B, C, X)
    return (best[2], [best[0], best[1], best[2]]) if best else (None, [])

def detect_equidistant_hot(series):
    hints = []
    if len(series) < 10: return hints
    for interval in [1, 2, 3, 4, 5]:
        if len(series) > interval * 2 and series[-1] == series[-1 - interval] == series[-1 - interval * 2]:
            hints.append(series[-1])
    return list(set(hints))

def check_cold_number(series, n):
    return len(series) >= 15 and n not in series[-15:]

def detect_package_numbers(series_b, series_s, series_g):
    hints = []
    if len(series_b) < 6: return hints
    recent_sets = [{series_b[i], series_s[i], series_g[i]}
                   for i in range(len(series_b) - 6, len(series_b))]
    for i in range(len(recent_sets) - 3):
        sorted_a = sorted(list(recent_sets[i]))
        if len(sorted_a) >= 3 and sorted_a[-1] - sorted_a[0] == 2:
            for shift in [5, 6]:
                target = {(n + shift) % 10 for n in sorted_a}
                if target.issubset(recent_sets[-1]):
                    hints.extend(list(target))
    return list(set(hints))

def detect_quad_vertices(series):
    hints = []
    if len(series) < 5: return hints
    recent = series[-10:]
    for i in range(len(recent) - 3):
        a, b, c = recent[i], recent[i + 1], recent[i + 2]
        if a == recent[-1] or abs(a - recent[-1]) == 1:
            hints.append((c + (b - a)) % 10)
    return list(set(hints))

def detect_big_small_alternation(series):
    if len(series) < 3: return []
    a, b, c = series[-3], series[-2], series[-1]
    is_big = lambda n: n >= 5
    if is_big(a) and not is_big(b) and is_big(c): return [0, 1, 2, 3, 4]
    if not is_big(a) and is_big(b) and not is_big(c): return [5, 6, 7, 8, 9]
    return []

def detect_companion_numbers(series_b, series_s, series_g, window_size=50):
    if len(series_b) < 10: return []
    recent = [{series_b[i], series_s[i], series_g[i]}
              for i in range(max(0, len(series_b) - window_size), len(series_b))]
    pair_freq = Counter([pair for s in recent if len(s) >= 2
                         for pair in itertools.combinations(sorted(s), 2)])
    hints = []
    for (n1, n2), freq in pair_freq.items():
        if freq >= 2:
            if n1 in recent[-1] and n2 not in recent[-1]: hints.append(n2)
            elif n2 in recent[-1] and n1 not in recent[-1]: hints.append(n1)
    return list(set(hints))

def detect_lianjin_patterns(series_b, series_s, series_g):
    hints = {'bai': [], 'shi': [], 'ge': []}
    if len(series_b) < 10: return hints
    latest_b, latest_s, latest_g = series_b[-1], series_s[-1], series_g[-1]
    lianjin_pairs = [({0, 2}, {3, 5}), ({0, 3}, {4, 7}),
                     ({1, 4}, {6, 9}), ({2, 5}, {6, 9})]
    for i in range(len(series_b) - 3):
        h_b, h_s, h_g = series_b[i], series_s[i], series_g[i]
        next_b, next_s, next_g = series_b[i + 1], series_s[i + 1], series_g[i + 1]
        for set1, set2 in lianjin_pairs:
            if (h_b in set1 and h_s in set1) or (h_b in set2 and h_s in set2):
                if (next_b in set1 and next_s in set1) or (next_b in set2 and next_s in set2):
                    if latest_b in set1 and latest_s in set1:
                        hints['bai'].extend(list(set2)); hints['shi'].extend(list(set2))
                    elif latest_b in set2 and latest_s in set2:
                        hints['bai'].extend(list(set1)); hints['shi'].extend(list(set1))
            if (h_s in set1 and h_g in set1) or (h_s in set2 and h_g in set2):
                if (next_s in set1 and next_g in set1) or (next_s in set2 and next_g in set2):
                    if latest_s in set1 and latest_g in set1:
                        hints['shi'].extend(list(set2)); hints['ge'].extend(list(set2))
                    elif latest_s in set2 and latest_g in set2:
                        hints['shi'].extend(list(set1)); hints['ge'].extend(list(set1))
    return {k: list(set(v)) for k, v in hints.items()}

def detect_international_flow(series_b, series_s, series_g):
    hints = {'bai': [], 'shi': [], 'ge': []}
    if len(series_b) < 10: return hints
    diff1 = (series_s[-1] - series_b[-1]) % 10
    diff2 = (series_g[-1] - series_s[-1]) % 10
    if diff1 == diff2 and diff1 != 0:
        hints['bai'].append((series_b[-1] + diff1) % 10)
        hints['shi'].append((series_s[-1] + diff2) % 10)
        hints['ge'].append((series_g[-1] + diff2) % 10)
    return {k: list(set(v)) for k, v in hints.items()}

def detect_next_number_mapping(series_b, series_s, series_g):
    hints = {'bai': [], 'shi': [], 'ge': []}
    if len(series_b) < 10: return hints
    for pos, series in [('bai', series_b), ('shi', series_s), ('ge', series_g)]:
        next_nums = next_number_history(series[:-1], series[-1])
        if next_nums:
            hints[pos].extend([num for num, _ in Counter(next_nums).most_common(2)])
    return hints

def detect_group_patterns(recent_digits):
    hints = []
    group_sets = [
        {0, 4, 5, 9}, {1, 4, 5, 9}, {1, 2, 7, 9}, {1, 3, 7, 8}, {1, 2, 6, 8},
        {0, 1, 4, 8}, {1, 2, 5, 9}, {1, 4, 7, 9}, {1, 3, 6, 9}, {0, 4, 7, 8},
        {0, 8, 9, 6}, {8, 0, 3, 6}, {1, 5, 8, 9}, {9, 2, 5, 1}, {8, 0, 4, 7}
    ]
    recent_set = set(recent_digits[-5:])
    for g_set in group_sets:
        intersect = recent_set.intersection(g_set)
        if 2 <= len(intersect) < 4:
            hints.extend(list(g_set - intersect))
    return list(set(hints))

def detect_pair_patterns(series_b, series_s, series_g):
    if len(series_b) < 5:
        return {'bai': [], 'shi': [], 'ge': []}
    pair_preds = {'bai': [], 'shi': [], 'ge': []}
    for i in range(len(series_b) - 1):
        if series_b[i] == series_b[-1] or series_s[i] == series_s[-1]:
            pair_preds['bai'].append((series_b[-1] + (series_b[i + 1] - series_b[i])) % 10)
            pair_preds['shi'].append((series_s[-1] + (series_s[i + 1] - series_s[i])) % 10)
        if series_s[i] == series_s[-1] or series_g[i] == series_g[-1]:
            pair_preds['shi'].append((series_s[-1] + (series_s[i + 1] - series_s[i])) % 10)
            pair_preds['ge'].append((series_g[-1] + (series_g[i + 1] - series_g[i])) % 10)
    return {k: list(set(v)) for k, v in pair_preds.items()}

# ---------- 新增：和值同尾智能扩展 ----------
def detect_sum_tail_extension(series_b, series_s, series_g, top_n=3):
    """查找历史同尾下一期最可能的和值尾数"""
    if len(series_b) < 5:
        return []
    sums = [(series_b[i] + series_s[i] + series_g[i]) for i in range(len(series_b))]
    tails = [s % 10 for s in sums]
    latest_tail = tails[-1]
    next_tails = Counter()
    for i in range(len(tails) - 1):
        if tails[i] == latest_tail:
            next_tails[tails[i + 1]] += 1
    if next_tails:
        return [t for t, _ in next_tails.most_common(top_n)]
    return [t for t, _ in Counter(tails).most_common(top_n)]

# ---------- 新增：杀两码 ----------
def kill_two_numbers(series_b, series_s, series_g, window=30):
    """近 window 期出现频率最低的两个数字"""
    all_nums = list(series_b[-window:]) + list(series_s[-window:]) + list(series_g[-window:])
    freq = Counter(all_nums)
    for n in range(10):
        freq.setdefault(n, 0)
    return sorted(range(10), key=lambda n: freq[n])[:2]

# ---------- 新增：双飞组合 ----------
def generate_pairs(candidates, max_pairs=10):
    if len(candidates) < 2:
        return []
    pairs = list(itertools.combinations(sorted(candidates), 2))
    return pairs[:max_pairs]

# ---------- 新增：综合打分收集 ----------
def collect_all_hints(series_b, series_s, series_g):
    hints = {'bai': Counter(), 'shi': Counter(), 'ge': Counter()}

    def add(pos, nums, weight=1):
        for n in nums:
            hints[pos][n] += weight

    # 平行四边形
    for pos, series in [('bai', series_b), ('shi', series_s), ('ge', series_g)]:
        para, _ = parallelogram_position(series)
        if para is not None:
            add(pos, [para], 2)

    # 等距热号
    for pos, series in [('bai', series_b), ('shi', series_s), ('ge', series_g)]:
        add(pos, detect_equidistant_hot(series), 2)

    # 大小交替
    for pos, series in [('bai', series_b), ('shi', series_s), ('ge', series_g)]:
        add(pos, detect_big_small_alternation(series), 1)

    # 四顶点
    for pos, series in [('bai', series_b), ('shi', series_s), ('ge', series_g)]:
        add(pos, detect_quad_vertices(series), 1)

    # 伴生号（全局）
    companion = detect_companion_numbers(series_b, series_s, series_g)
    for pos in ['bai', 'shi', 'ge']:
        add(pos, companion, 1)

    # 连襟
    lianjin = detect_lianjin_patterns(series_b, series_s, series_g)
    for pos in ['bai', 'shi', 'ge']:
        add(pos, lianjin[pos], 1)

    # 国际流向
    flow = detect_international_flow(series_b, series_s, series_g)
    for pos in ['bai', 'shi', 'ge']:
        add(pos, flow[pos], 2)

    # 下一号映射
    nmap = detect_next_number_mapping(series_b, series_s, series_g)
    for pos in ['bai', 'shi', 'ge']:
        add(pos, nmap[pos], 1)

    # 对子
    pair = detect_pair_patterns(series_b, series_s, series_g)
    for pos in ['bai', 'shi', 'ge']:
        add(pos, pair[pos], 1)

    # 组选模式（各位置独立）
    for pos, series in [('bai', series_b), ('shi', series_s), ('ge', series_g)]:
        add(pos, detect_group_patterns(series[-10:]), 0.5)

    # 包号（全局）
    package = detect_package_numbers(series_b, series_s, series_g)
    for pos in ['bai', 'shi', 'ge']:
        add(pos, package, 1)

    return hints

# ---------- 新增：回测 ----------
def backtest(series_b, series_s, series_g, lookback=20):
    n = len(series_b)
    start = max(10, n - lookback)
    results = []
    for i in range(start, n - 1):
        sb, ss, sg = series_b[:i + 1], series_s[:i + 1], series_g[:i + 1]
        hints = collect_all_hints(sb, ss, sg)
        pred_b = [num for num, _ in hints['bai'].most_common(3)]
        pred_s = [num for num, _ in hints['shi'].most_common(3)]
        pred_g = [num for num, _ in hints['ge'].most_common(3)]
        actual_b, actual_s, actual_g = series_b[i + 1], series_s[i + 1], series_g[i + 1]
        results.append({
            '期号': i + 1,
            '预测百位': pred_b, '实际百位': actual_b, '中百': actual_b in pred_b,
            '预测十位': pred_s, '实际十位': actual_s, '中十': actual_s in pred_s,
            '预测个位': pred_g, '实际个位': actual_g, '中个': actual_g in pred_g,
            '三位全中': (actual_b in pred_b) and (actual_s in pred_s) and (actual_g in pred_g),
        })
    return results

# ---------- 新增：输入解析 ----------
def parse_digit(raw):
    if raw is None:
        return None
    raw = raw.strip()
    if raw == "":
        return None
    if raw.isdigit() and 0 <= int(raw) <= 9:
        return int(raw)
    return None

# ==================== 侧边栏：数据源 ====================
st.sidebar.header("⚙️ 数据源配置")
data_mode = st.sidebar.radio(
    "选择数据模式",
    ["程序默认数据", "自行输入数据"],
    index=0,
    help="程序默认数据使用代码内置数据；自行输入模式可手动指定新一期的百/十/个位数字"
)

user_b = user_s = user_g = None

if data_mode == "自行输入数据":
    st.sidebar.markdown("### ✏️ 手动输入新一期")
    st.sidebar.caption("留空的字段 → 自动使用程序默认数据")
    raw_b = st.sidebar.text_input("百位 (0-9)", key="input_b", placeholder="留空 → 程序数据")
    raw_s = st.sidebar.text_input("十位 (0-9)", key="input_s", placeholder="留空 → 程序数据")
    raw_g = st.sidebar.text_input("个位 (0-9)", key="input_g", placeholder="留空 → 程序数据")

    user_b = parse_digit(raw_b)
    user_s = parse_digit(raw_s)
    user_g = parse_digit(raw_g)

    invalid = []
    for label, raw, parsed in [("百位", raw_b, user_b),
                                ("十位", raw_s, user_s),
                                ("个位", raw_g, user_g)]:
        if raw.strip() and parsed is None:
            invalid.append(label)
    if invalid:
        st.sidebar.warning(f"⚠️ {', '.join(invalid)} 输入无效（需 0-9），已忽略")

# 构建最终序列
has_user_input = any(x is not None for x in [user_b, user_s, user_g])
if has_user_input:
    new_b = user_b if user_b is not None else DEFAULT_B[-1]
    new_s = user_s if user_s is not None else DEFAULT_S[-1]
    new_g = user_g if user_g is not None else DEFAULT_G[-1]
    series_b = list(DEFAULT_B) + [new_b]
    series_s = list(DEFAULT_S) + [new_s]
    series_g = list(DEFAULT_G) + [new_g]
    st.sidebar.success(f"✅ 已追加新一期: **{new_b}{new_s}{new_g}**")
else:
    series_b = list(DEFAULT_B)
    series_s = list(DEFAULT_S)
    series_g = list(DEFAULT_G)
    st.sidebar.info("ℹ️ 使用程序默认数据")

st.sidebar.markdown("---")
st.sidebar.markdown("### 📍 当前用于过滤的最新一期")
c1, c2, c3 = st.sidebar.columns(3)
c1.metric("百位", series_b[-1])
c2.metric("十位", series_s[-1])
c3.metric("个位", series_g[-1])

st.sidebar.markdown("---")
st.sidebar.caption(f"数据长度: {len(series_b)} 期")

# ==================== 主界面 ====================
tab1, tab2, tab3 = st.tabs(["🎯 预测结果", "📊 回测", "📜 复盘"])

with tab1:
    st.subheader("🎯 预测候选号")

    hints = collect_all_hints(series_b, series_s, series_g)
    kills = kill_two_numbers(series_b, series_s, series_g)
    sum_tails = detect_sum_tail_extension(series_b, series_s, series_g, top_n=3)

    TOP_N = 5
    pred_b = [n for n, _ in hints['bai'].most_common(TOP_N)]
    pred_s = [n for n, _ in hints['shi'].most_common(TOP_N)]
    pred_g = [n for n, _ in hints['ge'].most_common(TOP_N)]

    pred_b_f = [n for n in pred_b if n not in kills] or pred_b
    pred_s_f = [n for n in pred_s if n not in kills] or pred_s
    pred_g_f = [n for n in pred_g if n not in kills] or pred_g

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("#### 🔢 百位候选")
        st.write(pred_b_f)
        st.caption(f"原始 Top{TOP_N}: {pred_b}")
    with col2:
        st.markdown("#### 🔢 十位候选")
        st.write(pred_s_f)
        st.caption(f"原始 Top{TOP_N}: {pred_s}")
    with col3:
        st.markdown("#### 🔢 个位候选")
        st.write(pred_g_f)
        st.caption(f"原始 Top{TOP_N}: {pred_g}")

    st.markdown("---")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("#### 🚫 杀两码（冷号）")
        st.write(kills)
        st.caption("近 30 期出现频率最低的两个数字，已从候选中排除")
    with col2:
        st.markdown("#### 🎯 和值同尾扩展")
        st.write(f"推荐和值尾数: {sum_tails}")

    st.markdown("---")
    st.markdown("#### ✈️ 双飞组合（Top 5）")
    pairs_b = generate_pairs(pred_b_f, 5)
    pairs_s = generate_pairs(pred_s_f, 5)
    pairs_g = generate_pairs(pred_g_f, 5)
    col1, col2, col3 = st.columns(3)
    col1.markdown("**百位双飞**")
    col1.write([''.join(map(str, p)) for p in pairs_b] or "—")
    col2.markdown("**十位双飞**")
    col2.write([''.join(map(str, p)) for p in pairs_s] or "—")
    col3.markdown("**个位双飞**")
    col3.write([''.join(map(str, p)) for p in pairs_g] or "—")

    st.markdown("---")
    st.markdown("#### 📋 组合号码（Top 20）")
    combos = []
    for b in pred_b_f[:3]:
        for s in pred_s_f[:3]:
            for g in pred_g_f[:3]:
                combos.append(f"{b}{s}{g}")
    combos = combos[:20]
    st.code("\n".join(combos) if combos else "—", language=None)

    st.markdown("---")
    st.markdown("#### 🎯 和值尾数过滤组合")
    filtered = [c for c in combos if (int(c[0]) + int(c[1]) + int(c[2])) % 10 in sum_tails]
    if filtered:
        st.code("\n".join(filtered), language=None)
    else:
        st.info("当前候选组合中没有匹配推荐和值尾数的组合")

with tab2:
    st.subheader("📊 回测结果")
    max_lb = max(10, min(30, len(series_b) - 12))
    lookback = st.slider("回测期数", 10, max_lb, min(20, max_lb))

    if st.button("🔬 运行回测", key="run_bt"):
        results = backtest(series_b, series_s, series_g, lookback=lookback)
        if not results:
            st.warning("数据不足，无法回测")
        else:
            df = pd.DataFrame(results)
            st.dataframe(df, use_container_width=True)

            total = len(df)
            hit_b = int(df['中百'].sum())
            hit_s = int(df['中十'].sum())
            hit_g = int(df['中个'].sum())
            hit_all = int(df['三位全中'].sum())

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("百位命中率", f"{hit_b / total * 100:.1f}%", f"{hit_b}/{total}")
            c2.metric("十位命中率", f"{hit_s / total * 100:.1f}%", f"{hit_s}/{total}")
            c3.metric("个位命中率", f"{hit_g / total * 100:.1f}%", f"{hit_g}/{total}")
            c4.metric("三位全中", f"{hit_all / total * 100:.1f}%", f"{hit_all}/{total}")

with tab3:
    st.subheader("📜 复盘：历史预测 vs 实际")
    max_lb = max(10, min(30, len(series_b) - 12))
    review_lb = st.slider("复盘期数", 10, max_lb, min(15, max_lb), key="review_slider")

    if st.button("📖 生成复盘", key="run_review"):
        results = backtest(series_b, series_s, series_g, lookback=review_lb)
        if not results:
            st.warning("数据不足")
        else:
            df = pd.DataFrame(results)
            st.dataframe(df, use_container_width=True)
            total = len(df)
            st.markdown(
                f"**统计**: 共 {total} 期 | "
                f"百位命中 {int(df['中百'].sum())} 期 | "
                f"十位命中 {int(df['中十'].sum())} 期 | "
                f"个位命中 {int(df['中个'].sum())} 期 | "
                f"全中 {int(df['三位全中'].sum())} 期"
            )

# ==================== 页脚 ====================
st.markdown("---")
st.caption("⚠️ 提示：彩票开奖为独立随机事件，本工具算法仅对历史数据做模式匹配，不改变中奖概率。回测命中率可能因过拟合而虚高，请理性使用。")
