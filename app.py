import streamlit as st
import pandas as pd
import re
import itertools
from collections import Counter
import io

# ==================== 页面设置 ====================
st.set_page_config(page_title="3D 智能预测", page_icon="🎯", layout="wide")
st.title("🎯 3D 3+1 定位法 (灵魂完全体)")
st.caption("V45.0 | 书本原版推演(交叉验证/AB方案) + 胆组/通杀/论坛数据全融合")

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
        if best is None or abs(diff) <= abs((best[2] - best[1]) % 10): best = (B, C, X)
    return (best[2], [best[0], best[1], best[2]]) if best else (None, [])
def detect_equidistant_hot(series):
    hints = []
    if len(series) < 10: return hints
    for interval in [1, 2, 3, 4, 5]:
        if len(series) > interval * 2 and series[-1] == series[-1-interval] == series[-1-interval*2]: hints.append(series[-1])
    return list(set(hints))
def check_cold_number(series, n): return len(series) >= 15 and n not in series[-15:]
def detect_package_numbers(series_b, series_s, series_g):
    hints = []
    if len(series_b) < 6: return hints
    recent_sets = [{series_b[i], series_s[i], series_g[i]} for i in range(len(series_b) - 6, len(series_b))]
    for i in range(len(recent_sets) - 3):
        sorted_a = sorted(list(recent_sets[i]))
        if len(sorted_a) >= 3 and sorted_a[-1] - sorted_a[0] == 2:
            for shift in [5, 6]: 
                target = {(n + shift) % 10 for n in sorted_a}
                if target.issubset(recent_sets[-1]): hints.extend(list(target))
    return list(set(hints))
def detect_quad_vertices(series):
    hints = []
    if len(series) < 5: return hints
    recent = series[-10:]
    for i in range(len(recent) - 3):
        a, b, c = recent[i], recent[i+1], recent[i+2]
        if a == recent[-1] or abs(a - recent[-1]) == 1: hints.append((c + (b - a)) % 10)
    return list(set(hints))
def detect_big_small_alternation(series):
    if len(series) < 3: return []
    a, b, c = series[-3], series[-2], series[-1]; is_big = lambda n: n >= 5
    if is_big(a) and not is_big(b) and is_big(c): return [0, 1, 2, 3, 4]
    if not is_big(a) and is_big(b) and not is_big(c): return [5, 6, 7, 8, 9]
    return []
def detect_companion_numbers(series_b, series_s, series_g, window_size=50):
    if len(series_b) < 10: return []
    recent = [{series_b[i], series_s[i], series_g[i]} for i in range(max(0, len(series_b) - window_size), len(series_b))]
    pair_freq = Counter([pair for s in recent if len(s)>=2 for pair in itertools.combinations(sorted(s), 2)])
    hints = []
    for (n1, n2), freq in pair_freq.items():
        if freq >= 2:
            if n1 in recent[-1] and n2 not in recent[-1]: hints.append(n2)
            elif n2 in recent[-1] and n1 not in recent[-1]: hints.append(n1)
    return list(set(hints))
def detect_lianjin_patterns(series_b, series_s, series_g):
    hints = {'bai': [], 'shi': [], 'ge': []}
    if len(series_b) < 10: return hints
    latest_b, latest_s = series_b[-1], series_s[-1]
    lianjin_pairs = [({0, 2}, {3, 5}), ({0, 3}, {4, 7}), ({1, 4}, {6, 9}), ({2, 5}, {6, 9})]
    for i in range(len(series_b) - 3):
        h_b, h_s = series_b[i], series_s[i]; next_b, next_s = series_b[i+1], series_s[i+1]
        for set1, set2 in lianjin_pairs:
            if (h_b in set1 and h_s in set1) or (h_b in set2 and h_s in set2):
                if (next_b in set1 and next_s in set1) or (next_b in set2 and next_s in set2):
                    if (latest_b in set1 and latest_s in set1): hints['bai'].extend(list(set2)); hints['shi'].extend(list(set2))
                    elif (latest_b in set2 and latest_s in set2): hints['bai'].extend(list(set1)); hints['shi'].extend(list(set1))
    return {k: list(set(v)) for k, v in hints.items()}
def detect_international_flow(series_b, series_s, series_g):
    hints = {'bai': [], 'shi': [], 'ge': []}
    if len(series_b) < 10: return hints
    diff1, diff2 = (series_s[-1] - series_b[-1]) % 10, (series_g[-1] - series_s[-1]) % 10
    if diff1 == diff2 and diff1 != 0:
        hints['bai'].append((series_b[-1] + diff1) % 10); hints['shi'].append((series_s[-1] + diff2) % 10); hints['ge'].append((series_g[-1] + diff2) % 10)
    return {k: list(set(v)) for k, v in hints.items()}
def detect_next_number_mapping(series_b, series_s, series_g):
    hints = {'bai': [], 'shi': [], 'ge': []}
    if len(series_b) < 10: return hints
    for pos, series in [('bai', series_b), ('shi', series_s), ('ge', series_g)]:
        next_nums = next_number_history(series[:-1], series[-1])
        if next_nums: hints[pos].extend([num for num, _ in Counter(next_nums).most_common(2)])
    return hints
def detect_group_patterns(recent_digits):
    hints = []
    group_sets = [{0, 4, 5, 9}, {1, 4, 5, 9}, {1, 2, 7, 9}, {1, 3, 7, 8}, {1, 2, 6, 8}, {0, 1, 4, 8}, {1, 2, 5, 9}, {1, 4, 7, 9}, {1, 3, 6, 9}, {0, 4, 7, 8}, {0, 8, 9, 6}, {8, 0, 3, 6}, {1, 5, 8, 9}, {9, 2, 5, 1}, {8, 0, 4, 7}]
    recent_set = set(recent_digits[-5:])
    for g_set in group_sets:
        intersect = recent_set.intersection(g_set)
        if 2 <= len(intersect) < 4: hints.extend(list(g_set - intersect))
    return list(set(hints))
def detect_pair_patterns(series_b, series_s, series_g):
    if len(series_b) < 5: return {'bai': [], 'shi': [], 'ge': []}
    pair_preds = {'bai': [], 'shi': [], 'ge': []}
    for i in range(len(series_b) - 1):
        if series_b[i] == series_b[-1] or series_s[i] == series_s[-1]:
            pair_preds['bai'].append((series_b[-1] + (series_b[i+1] - series_b[i])) % 10)
            pair_preds['shi'].append((series_s[-1] + (series_s[i+1] - series_s[i])) % 10)
    return pair_preds
def four_charts_candidates(series, top_n=4, is_ten_day=False, hints_dict=None):
    latest = series[-1]; votes = {}; hit_counts = Counter()
    def add(nums, weight=1, name=""):
        if not nums: return
        for n in nums:
            votes[n] = votes.get(n, 0) + weight
            if name: hit_counts[n] += 1
    add(sister_numbers(latest), 3, "边号"); add(cousin_numbers(latest), 2, "表亲")
    add(same_road(latest), 3.5 if is_ten_day else 1.5, "同路")
    if is_ten_day: add([latest], 2.5, "重号")
    hn = next_number_history(series[:-1], latest)
    if hn: add([hn[-1]], 2, "下号")
    px, _ = parallelogram_position(series)
    if px is not None: add([px], 3, "平四")
    if q_hints := detect_quad_vertices(series): add(q_hints, 3.5, "四顶点")
    if bs_hints := detect_big_small_alternation(series): add(bs_hints, 3.5, "交替")
    if hints_dict:
        for k, v in hints_dict.items(): add(v, 4 if k in ['companion', 'intl'] else 3.5, k)
    for n, count in hit_counts.items():
        if count >= 3: votes[n] += 5
    for n in list(votes.keys()):
        if check_cold_number(series, n): votes[n] *= 0.2
    return [n for n, _ in sorted(votes.items(), key=lambda x: -x[1])[:top_n]]

def detect_tail_resonance(history_sums, mode='all'):
    if not history_sums: return []
    tails = [s % 10 for s in history_sums]
    if mode == 'odd': tails = tails[0::2]
    elif mode == 'even': tails = tails[1::2]
    if len(tails) < 5: return []
    recent = tails[-10:]; last_tail = recent[-1]; resonance = Counter()
    for t in sister_numbers(last_tail): resonance[t] += 1
    for t in cousin_numbers(last_tail): resonance[t] += 1
    for t in same_road(last_tail): resonance[t] += 1
    if mode.startswith('ten_day_'): resonance[last_tail] += 3
    return [t for t, score in resonance.most_common(3)]

def detect_sum_value_advanced(history_sums, mode='all'):
    if not history_sums: return []
    sums = history_sums
    if mode == 'odd': sums = sums[0::2]
    elif mode == 'even': sums = sums[1::2]
    if len(sums) < 5: return []
    recent = sums[-10:]; candidates = []
    if len(recent) >= 3:
        a, b, c = recent[-3], recent[-2], recent[-1]
        if a + 1 == b and b + 1 == c: candidates.append(c + 1)
        elif a - 1 == b and b - 1 == c: candidates.append(c - 1)
    if len(recent) >= 4:
        for i in range(len(recent)-3):
            p1, p2, p3 = recent[i], recent[i+1], recent[i+2]
            if abs(p2 - p1) >= 2: candidates.append(p3 + (p2 - p1))
    if recent: candidates.extend(sister_numbers(recent[-1]))
    counter = Counter(candidates)
    top = [s for s, c in counter.items() if c >= 2 and 0 <= s <= 27]
    return top if top else [s for s, c in counter.most_common(3) if 0 <= s <= 27]

# ==================== 解析函数 ====================
def parse_nums(s): return [int(x) for x in re.findall(r'\d', s)]
def parse_hezhi_range(s):
    s = s.replace('，', ',')
    if not s: return []
    vals = set()
    for p in s.split(','):
        if '-' in p:
            try: vals.update(range(min(map(int, p.split('-'))), max(map(int, p.split('-')))+1))
            except: pass
        elif p.isdigit(): vals.add(int(p))
    return sorted(list(vals))

# ==================== 侧边栏：外部大神数据台 ====================
with st.sidebar:
    st.header("📡 论坛大神数据监控")
    master_kill_b = st.text_input("大神百位杀码 (如 3,7)", "")
    master_fix5_b = st.text_input("大神百位定5码 (如 02468)", "")
    master_dantuo = st.text_input("大神双胆 (如 1,5)", "")
    if master_kill_b or master_fix5_b or master_dantuo: st.success("✅ 外部条件已同步生效")

    st.markdown("---")
    st.header("📁 基础数据管理")
    uploaded_file = st.file_uploader("上传您的 Excel/CSV", type=['xlsx', 'csv'])
    if uploaded_file is not None:
        try:
            if uploaded_file.name.endswith('.csv'): df = pd.read_csv(uploaded_file)
            else: df = pd.read_excel(uploaded_file)
            cols = df.columns
            issue_col = next((c for c in cols if '期号' in c or 'issue' in c.lower()), None)
            bai_col = next((c for c in cols if '百' in c or 'bai' in c.lower()), None)
            shi_col = next((c for c in cols if '十' in c or 'shi' in c.lower()), None)
            ge_col = next((c for c in cols if '个' in c or 'ge' in c.lower()), None)
            if issue_col and bai_col and shi_col and ge_col:
                df = df[[issue_col, bai_col, shi_col, ge_col]]
                df.columns = ['issue', 'bai', 'shi', 'ge']
                df['issue'] = df['issue'].astype(str)
                st.session_state['data_ready'] = df.sort_values('issue').reset_index(drop=True)
                st.success(f"成功加载 {len(df)} 期！")
            else: st.error("表格格式不匹配。")
        except Exception as e: st.error(f"读取错误: {e}")

    new_issue = st.text_input("手工录入最新期号", "")
    new_num = st.text_input("手工录入开奖号", "")
    if st.button("➕ 追加", use_container_width=True):
        if len(new_num) == 3 and new_issue:
            new_row = pd.DataFrame({'issue': [new_issue], 'bai': [int(new_num[0])], 'shi': [int(new_num[1])], 'ge': [int(new_num[2])]})
            current_df = st.session_state.get('data_ready', load_builtin_data())
            st.session_state['data_ready'] = pd.concat([current_df, new_row], ignore_index=True).drop_duplicates(subset=['issue']).sort_values('issue').reset_index(drop=True)
            st.success(f"已追加！")

@st.cache_data
def load_builtin_data():
    raw = """2026312,4,0,8|2026313,3,4,6|2026314,5,8,4|2026315,7,6,6|2026316,1,4,5|2026317,3,0,0|2026318,2,2,6|2026319,5,6,7"""
    data_list = []
    for item in raw.split('|'):
        parts = item.split(',')
        data_list.append({'issue': parts[0], 'bai': int(parts[1]), 'shi': int(parts[2]), 'ge': int(parts[3])})
    return pd.DataFrame(data_list)

if 'data_ready' not in st.session_state: st.session_state['data_ready'] = load_builtin_data()
df = st.session_state['data_ready']

# ==================== 主界面 ====================
records = df.to_dict('records')
latest = records[-1]
st.write(f"📊 **当前数据：** {len(records)} 期 | **最新：** `{latest['issue']} 开 {latest['bai']}{latest['shi']}{latest['ge']}`")

st.markdown("### 分析模式")
col_m1, col_m2 = st.columns([3, 1])
with col_m1: mode = st.radio("走势类型：", ["综合", "单期", "双期"], horizontal=True)
with col_m2: st.write("") 

# ==================== 号码胆组 (区间范围版) ====================
with st.expander("🎯 号码胆组精准过滤 (支持去重与范围)", expanded=False):
    selected_nums = st.multiselect("点击选择号码胆组:", options=list(range(10)), default=[])
    col_t1, col_t2 = st.columns([2, 1])
    with col_t1: hit_range = st.slider("允许命中的个数范围 (最少 - 最多):", min_value=0, max_value=3, value=(1, 1))
    with col_t2: unique_only = st.checkbox("重复算1个 (去重)", value=True)

# ==================== 杀号与过滤 ====================
with st.expander("⚙️ 杀号与辅助过滤", expanded=True):
    st.markdown("**【定位杀号】** (精准到位置)")
    col_k1, col_k2, col_k3 = st.columns(3)
    with col_k1: kill_b = st.text_input("杀百位", "")
    with col_k2: kill_s = st.text_input("杀十位", "")
    with col_k3: kill_g = st.text_input("杀个位", "")
    
    st.markdown("**【全局通杀】** (不论位置，包含即杀)")
    kill_all = st.text_input("输入通杀数字 (如 0,9)", "")
    
    st.markdown("**【其他过滤】**")
    col_o1, col_o2, col_o3 = st.columns(3)
    with col_o1: hezhi = st.text_input("和值范围 (如 9-18)", "")
    with col_o2: hewei = st.text_input("合尾 (如 1,4,7)", "")
    with col_o3: baoxing = st.text_input("包星 (如 3,*,8)", "")

if st.button("🚀 开始融合预测", use_container_width=True, type="primary"):
    if mode == "单期": window = [r for r in records if int(str(r['issue'])[-1]) % 2 != 0]
    elif mode == "双期": window = [r for r in records if int(str(r['issue'])[-1]) % 2 == 0]
    else: window = records
    
    series_b = [r['bai'] for r in window]; series_s = [r['shi'] for r in window]; series_g = [r['ge'] for r in window]
    history_sums = [r['bai'] + r['shi'] + r['ge'] for r in window]
    
    # 基础定位
    bai_c = four_charts_candidates(series_b)
    shi_c = four_charts_candidates(series_s)
    ge_c = four_charts_candidates(series_g)
    group_pool = sorted(list(set(bai_c + shi_c + ge_c)))
    
    st.subheader("🎯 四张图综合定位")
    st.info(f"**百位：** {bai_c} | **十位：** {shi_c} | **个位：** {ge_c}")
    st.success(f"**核心池：** {group_pool} (共 {len(group_pool)} 码)")
    
    # 【回归的灵魂】和值与和尾
    mode_key = 'odd' if mode == '单期' else 'even' if mode == '双期' else 'all'
    tail_targets = detect_tail_resonance(history_sums, mode_key)
    sum_targets = detect_sum_value_advanced(history_sums, mode_key)
    cross_hits = [s for s in sum_targets if (s % 10) in tail_targets]

    st.markdown("### ⚡ 降维打击与终极交叉验证")
    st.write(f"**和尾多重形态共振锁定：** `{tail_targets}`")
    st.write(f"**射线交汇锁定顶点和值：** `{sum_targets}`")
    if cross_hits: st.error(f"🔥🔥 **终极交叉验证命中** 🔥🔥 黄金和值为：`{cross_hits}`")
    else: st.warning("⚠️ 当前和值与和尾未形成交叉共振，建议轻仓。")

    # 【回归的灵魂】AB方案反推
    st.markdown("### 💡 实战定二抓一（包星）与反推")
    if len(bai_c) >= 2 and len(ge_c) >= 2:
        b1, g1 = bai_c[0], ge_c[0]; b2, s1 = bai_c[1], shi_c[0]
        found = False
        if sum_targets:
            for core_sum in sum_targets:
                cal_shi = core_sum - b1 - g1
                if 0 <= cal_shi <= 9:
                    st.write(f"🔮 **方案A反推**：假设和值为 `{core_sum}`，百位定 `{b1}`，个位定 `{g1}` ➡️ 十位必为：**`{cal_shi}`**")
                    found = True; break
            if not found: st.write("⚠️ 方案A当前无法完美反推。")
        st.write(f"👉 **推荐包星方案：** 方案A（百`{b1}` + 个`{g1}`） 或 方案B（百`{b2}` + 十`{s1}`）")

    # 开始过滤
    combos = list(itertools.product(group_pool, repeat=3))
    
    st.markdown("### 🛡️ 过滤执行报告")
    
    # 1. 论坛大神数据
    if master_kill_b:
        mk = parse_nums(master_kill_b); before = len(combos); combos = [c for c in combos if c[0] not in mk]
        st.write(f"🔻 大神百位杀码 `{mk}`：剔除 {before - len(combos)} 注")
    if master_fix5_b:
        mf = parse_nums(master_fix5_b); before = len(combos); combos = [c for c in combos if c[0] in mf]
        st.write(f"🔒 大神百位5码 `{mf}`：剩余 {len(combos)} 注")
    if master_dantuo:
        md = parse_nums(master_dantuo); before = len(combos); combos = [c for c in combos if len(set(c) & set(md)) >= 1]
        st.write(f"🎯 大神双胆 `{md}` (至少中1)：剩余 {len(combos)} 注")

    # 2. 号码胆组
    if selected_nums:
        before = len(combos); target_set = set(selected_nums); new_combos = []
        min_hit, max_hit = hit_range
        for c in combos:
            actual_hit = len(set(c) & target_set) if unique_only else sum(1 for x in c if x in target_set)
            if min_hit <= actual_hit <= max_hit: new_combos.append(c)
        combos = new_combos
        st.write(f"🎯 **号码胆组** (选 `{selected_nums}`，要求 `{min_hit}-{max_hit}` 个)：剩余 {len(combos)} 注")

    # 3. 定位杀号
    kb, ks, kg = parse_nums(kill_b), parse_nums(kill_s), parse_nums(kill_g)
    if kb: combos = [c for c in combos if c[0] not in kb]
    if ks: combos = [c for c in combos if c[1] not in ks]
    if kg: combos = [c for c in combos if c[2] not in kg]
    
    # 4. 全局通杀
    ka = parse_nums(kill_all)
    if ka:
        before = len(combos); combos = [c for c in combos if not any(x in ka for x in c)]
        st.write(f"💀 **全局通杀** `{ka}` (包含即杀)：剔除 {before - len(combos)} 注")
        
    # 5. 和值/合尾/包星
    hz_set = parse_hezhi_range(hezhi); hw_set = parse_nums(hewei)
    if hz_set: combos = [c for c in combos if sum(c) in hz_set]
    if hw_set: combos = [c for c in combos if (sum(c) % 10) in hw_set]
    if baoxing:
        try:
            pats = baoxing.replace('，', ',').split(',')
            def match_bx(c):
                for p in pats:
                    if p == "*": continue
                    p = p.strip()
                    if len(p) == 3 and (p[0] == '*' or int(p[0]) == c[0]) and (p[1] == '*' or int(p[1]) == c[1]) and (p[2] == '*' or int(p[2]) == c[2]): return True
                return False
            combos = [c for c in combos if match_bx(c)]
        except: pass

    # 提取组选
    group_combos = sorted(list(set(tuple(sorted(c)) for c in combos)), key=lambda x: (x[0], x[1], x[2]))
    
    st.subheader("🔥 最终收口结果")
    col_r1, col_r2 = st.columns([1, 1])
    with col_r1:
        st.markdown(f"#### 🎲 纯组选（{len(group_combos)} 注）")
        st.write(" ".join([f"`{c[0]}{c[1]}{c[2]}`" for c in group_combos[:100]]))
        if len(group_combos) > 100: st.caption("(仅展示前 100 注)")
    with col_r2:
        st.markdown(f"#### 💠 直选大底（{len(combos)} 注）")
        st.write(" ".join([f"`{c[0]}{c[1]}{c[2]}`" for c in combos[:100]]))
        if len(combos) > 100: st.caption("(仅展示前 100 注)")
