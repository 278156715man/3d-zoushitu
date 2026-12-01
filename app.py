import streamlit as st
import pandas as pd
import re
import itertools
from collections import Counter
import io

# ==================== 页面设置 ====================
st.set_page_config(page_title="3D 智能预测", page_icon="🎯", layout="wide")
st.title("🎯 3D 3+1 定位法 (极客全功能版)")
st.caption("V40.0 破釜沉舟最终版 | 修复和值/合尾过滤，补全容错定胆")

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
    nums = [series[i + 1] for i in range(len(series) - 1) if series[i] == target]
    return nums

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
    latest = series[-1]
    for interval in [1, 2, 3, 4, 5]:
        if len(series) > interval * 2 and latest == series[-1-interval] == series[-1-interval*2]:
            hints.append(latest)
    return list(set(hints))

def check_cold_number(series, n):
    if len(series) < 15: return False
    return n not in series[-15:]

def detect_package_numbers(series_b, series_s, series_g):
    hints = []
    if len(series_b) < 6: return hints
    recent_sets = [{series_b[i], series_s[i], series_g[i]} for i in range(len(series_b) - 6, len(series_b))]
    latest_set = recent_sets[-1]
    for i in range(len(recent_sets) - 3):
        sorted_a = sorted(list(recent_sets[i]))
        if len(sorted_a) >= 3 and sorted_a[-1] - sorted_a[0] == 2:
            for shift in [5, 6]: 
                target = {(n + shift) % 10 for n in sorted_a}
                if target.issubset(latest_set): hints.extend(list(target))
    return list(set(hints))

def detect_quad_vertices(series):
    hints = []
    if len(series) < 5: return hints
    recent = series[-10:]; latest = recent[-1]
    for i in range(len(recent) - 3):
        a, b, c = recent[i], recent[i+1], recent[i+2]
        if a == latest or abs(a - latest) == 1: hints.append((c + (b - a)) % 10)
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
    recent = [{series_b[i], series_s[i], series_g[i]} for i in range(max(0, len(series_b) - window_size), len(series_b))]
    pair_freq = Counter([pair for s in recent if len(s)>=2 for pair in itertools.combinations(sorted(s), 2)])
    latest = recent[-1]; hints = []
    for (n1, n2), freq in pair_freq.items():
        if freq >= 2:
            if n1 in latest and n2 not in latest: hints.append(n2)
            elif n2 in latest and n1 not in latest: hints.append(n1)
    return list(set(hints))

def detect_lianjin_patterns(series_b, series_s, series_g):
    hints = {'bai': [], 'shi': [], 'ge': []}
    if len(series_b) < 10: return hints
    latest_b, latest_s, latest_g = series_b[-1], series_s[-1], series_g[-1]
    lianjin_pairs = [({0, 2}, {3, 5}), ({0, 3}, {4, 7}), ({1, 4}, {6, 9}), ({2, 5}, {6, 9})]
    for i in range(len(series_b) - 3):
        h_b, h_s, h_g = series_b[i], series_s[i], series_g[i]
        next_b, next_s, next_g = series_b[i+1], series_s[i+1], series_g[i+1]
        for set1, set2 in lianjin_pairs:
            if (h_b in set1 and h_s in set1) or (h_b in set2 and h_s in set2):
                if (next_b in set1 and next_s in set1) or (next_b in set2 and next_s in set2):
                    if (latest_b in set1 and latest_s in set1): hints['bai'].extend(list(set2)); hints['shi'].extend(list(set2))
                    elif (latest_b in set2 and latest_s in set2): hints['bai'].extend(list(set1)); hints['shi'].extend(list(set1))
    return {k: list(set(v)) for k, v in hints.items()}

def detect_international_flow(series_b, series_s, series_g):
    hints = {'bai': [], 'shi': [], 'ge': []}
    if len(series_b) < 10: return hints
    latest_b, latest_s, latest_g = series_b[-1], series_s[-1], series_g[-1]
    diff1, diff2 = (latest_s - latest_b) % 10, (latest_g - latest_s) % 10
    if diff1 == diff2 and diff1 != 0:
        hints['bai'].append((latest_b + diff1) % 10); hints['shi'].append((latest_s + diff2) % 10); hints['ge'].append((latest_g + diff2) % 10)
    return {k: list(set(v)) for k, v in hints.items()}

def detect_next_number_mapping(series_b, series_s, series_g):
    hints = {'bai': [], 'shi': [], 'ge': []}
    if len(series_b) < 10: return hints
    for pos, series, latest in [('bai', series_b, series_b[-1]), ('shi', series_s, series_s[-1]), ('ge', series_g, series_g[-1])]:
        next_nums = next_number_history(series[:-1], latest)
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
    latest = series[-1]
    votes = {}; hit_counts = Counter()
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
        if hints_dict.get('companion'): add(hints_dict['companion'], 4, "结伴")
        if hints_dict.get('hot'): add(hints_dict['hot'], 5, "热号")
        if hints_dict.get('package'): add(hints_dict['package'], 4.5, "打包")
        if hints_dict.get('lianjin'): add(hints_dict['lianjin'], 3.5, "连襟")
        if hints_dict.get('intl'): add(hints_dict['intl'], 4, "流水")
        if hints_dict.get('next_num'): add(hints_dict['next_num'], 3.5, "映射")
        if hints_dict.get('group'): add(hints_dict['group'], 3.5, "集团")
        if hints_dict.get('pair'): add(hints_dict['pair'], 2.5, "对子")

    for n, count in hit_counts.items():
        if count >= 3: votes[n] += 5
    for n in list(votes.keys()):
        if check_cold_number(series, n): votes[n] *= 0.2
    return [n for n, _ in sorted(votes.items(), key=lambda x: -x[1])[:top_n]]

# ==================== 和值与和尾探测 ====================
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
            try:
                start, end = map(int, p.split('-'))
                vals.update(range(min(start, end), max(start, end) + 1))
            except: pass
        elif p.isdigit(): vals.add(int(p))
    return sorted(list(vals))

# ==================== 侧边栏：数据管理 ====================
with st.sidebar:
    st.header("📁 数据管理")
    st.info("✅ 已默认加载内置数据。")
    
    uploaded_file = st.file_uploader("或上传您自己的 Excel/CSV", type=['xlsx', 'csv'])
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
                st.success(f"成功覆盖加载 {len(df)} 期！")
            else: st.error("表格格式不匹配。")
        except Exception as e: st.error(f"读取错误: {e}")

    st.markdown("---")
    st.subheader("📝 人工录入最新期")
    new_issue = st.text_input("期号 (如 2026320)", "")
    new_num = st.text_input("开奖号 (如 123)", "")
    if st.button("➕ 追加数据", use_container_width=True):
        if len(new_num) == 3 and new_issue:
            new_row = pd.DataFrame({'issue': [new_issue], 'bai': [int(new_num[0])], 'shi': [int(new_num[1])], 'ge': [int(new_num[2])]})
            current_df = st.session_state.get('data_ready', load_builtin_data())
            st.session_state['data_ready'] = pd.concat([current_df, new_row], ignore_index=True).drop_duplicates(subset=['issue']).sort_values('issue').reset_index(drop=True)
            st.success(f"已追加 {new_issue} 期！")

@st.cache_data
def load_builtin_data():
    raw = """2026312,4,0,8|2026313,3,4,6|2026314,5,8,4|2026315,7,6,6|2026316,1,4,5|2026317,3,0,0|2026318,2,2,6|2026319,5,6,7"""
    data_list = []
    for item in raw.split('|'):
        parts = item.split(',')
        data_list.append({'issue': parts[0], 'bai': int(parts[1]), 'shi': int(parts[2]), 'ge': int(parts[3])})
    return pd.DataFrame(data_list)

if 'data_ready' not in st.session_state:
    st.session_state['data_ready'] = load_builtin_data()
df = st.session_state['data_ready']

# ==================== 主界面 ====================
records = df.to_dict('records')
latest = records[-1]
st.write(f"📊 **当前数据：** {len(records)} 期 | **最新：** `{latest['issue']} 开 {latest['bai']}{latest['shi']}{latest['ge']}`")

st.markdown("### 分析模式选择")
col_m1, col_m2 = st.columns([3, 1])
with col_m1: mode = st.radio("请选择走势类型：", ["综合", "单期", "双期", "十天一选(尾)"], horizontal=True)
with col_m2: ten_tail = st.selectbox("十天一选尾数", [str(i) for i in range(10)]) if mode == "十天一选(尾)" else None

with st.expander("⚙️ 点击展开：高级过滤与杀号", expanded=True):
    col1, col2, col3, col4 = st.columns(4)
    with col1: 
        dantuo = st.text_input("定胆 (逗号分隔)", "", help="输入0-3个胆码")
        # 【修复】补全定胆容错模式
        dantuo_mode = st.selectbox("定胆命中模式", ["不限", "全部包含", "中1个", "中2个", "中3个"])
    with col2: 
        hezhi = st.text_input("和值范围 (如 9-18)", "")
        hewei = st.text_input("合尾 (如 1,4,7)", "")
    with col3: kill_b = st.text_input("杀百位", ""); kill_s = st.text_input("杀十位", "")
    with col4: kill_g = st.text_input("杀个位", ""); baoxing = st.text_input("包星 (如 3,*,8)", "")

tab1, tab2 = st.tabs(["🚀 本期预测", "🔍 批量回测20期"])

def run_analysis(window, is_ten, mode_key):
    series_b = [r['bai'] for r in window]
    series_s = [r['shi'] for r in window]
    series_g = [r['ge'] for r in window]
    history_sums = [r['bai'] + r['shi'] + r['ge'] for r in window]
    
    companion_hints = detect_companion_numbers(series_b, series_s, series_g)
    package_hints = detect_package_numbers(series_b, series_s, series_g)
    lianjin_hints = detect_lianjin_patterns(series_b, series_s, series_g)
    intl_hints = detect_international_flow(series_b, series_s, series_g)
    next_hints = detect_next_number_mapping(series_b, series_s, series_g)
    group_hints = detect_group_patterns([x for r in window[-5:] for x in [r['bai'], r['shi'], r['ge']]])
    pair_hints = detect_pair_patterns(series_b, series_s, series_g)
    
    hot_b, hot_s, hot_g = detect_equidistant_hot(series_b), detect_equidistant_hot(series_s), detect_equidistant_hot(series_g)
    
    bai_c = four_charts_candidates(series_b, is_ten_day=is_ten, hints_dict={'companion': companion_hints, 'package': package_hints, 'hot': hot_b, 'lianjin': lianjin_hints['bai'], 'intl': intl_hints['bai'], 'next_num': next_hints['bai'], 'group': group_hints, 'pair': pair_hints['bai']})
    shi_c = four_charts_candidates(series_s, is_ten_day=is_ten, hints_dict={'companion': companion_hints, 'package': package_hints, 'hot': hot_s, 'lianjin': lianjin_hints['shi'], 'intl': intl_hints['shi'], 'next_num': next_hints['shi'], 'group': group_hints, 'pair': pair_hints['shi']})
    ge_c = four_charts_candidates(series_g, is_ten_day=is_ten, hints_dict={'companion': companion_hints, 'package': package_hints, 'hot': hot_g, 'lianjin': lianjin_hints['ge'], 'intl': intl_hints['ge'], 'next_num': next_hints['ge'], 'group': group_hints, 'pair': pair_hints['ge']})
    
    group_pool = sorted(list(set(bai_c + shi_c + ge_c)))
    tail_targets = detect_tail_resonance(history_sums, mode_key)
    sum_targets = detect_sum_value_advanced(history_sums, mode_key)
    cross_hits = [s for s in sum_targets if (s % 10) in tail_targets]
    
    return bai_c, shi_c, ge_c, group_pool, tail_targets, sum_targets, cross_hits

with tab1:
    if st.button("🚀 开始预测与过滤", use_container_width=True, type="primary"):
        if mode == "单期": window = [r for r in records if int(str(r['issue'])[-1]) % 2 != 0]
        elif mode == "双期": window = [r for r in records if int(str(r['issue'])[-1]) % 2 == 0]
        elif mode == "十天一选(尾)": window = [r for r in records if str(r['issue'])[-1] == ten_tail]
        else: window = records
        
        is_ten = mode.startswith("十天")
        mode_key = 'odd' if mode == '单期' else 'even' if mode == '双期' else f'ten_day_{ten_tail}' if mode == '十天一选(尾)' else 'all'
        
        bai_c, shi_c, ge_c, group_pool, tail_targets, sum_targets, cross_hits = run_analysis(window, is_ten, mode_key)
        
        st.subheader("🎯 四张图综合定位")
        st.info(f"**百位：** {bai_c} \n\n**十位：** {shi_c} \n\n**个位：** {ge_c}")
        st.success(f"**核心池：** {group_pool} (共 {len(group_pool)} 码)")
        
        st.markdown("### ⚡ 降维打击与终极交叉验证")
        st.write(f"**和尾多重形态共振锁定：** `{tail_targets}`")
        st.write(f"**射线交汇锁定顶点和值：** `{sum_targets}`")
        if cross_hits: st.error(f"🔥🔥 **终极交叉验证命中** 🔥🔥 黄金和值为：`{cross_hits}`")
        else: st.warning("⚠️ 当前和值与和尾未形成交叉共振，建议轻仓。")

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

        combos = list(itertools.product(group_pool, repeat=3))
        
        # 【修复】杀号过滤
        kb, ks, kg = parse_nums(kill_b), parse_nums(kill_s), parse_nums(kill_g)
        if kb: combos = [c for c in combos if c[0] not in kb]
        if ks: combos = [c for c in combos if c[1] not in ks]
        if kg: combos = [c for c in combos if c[2] not in kg]
        
        # 包星过滤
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
            except Exception as e: st.error(f"包星解析失败: {e}")
            
        # 【修复】定胆容错过滤
        dt = parse_nums(dantuo)
        if dt:
            if dantuo_mode == "全部包含": combos = [c for c in combos if set(dt).issubset(set(c))]
            elif dantuo_mode == "中1个": combos = [c for c in combos if len(set(c)&set(dt)) == 1]
            elif dantuo_mode == "中2个": combos = [c for c in combos if len(set(c)&set(dt)) == 2]
            elif dantuo_mode == "中3个": combos = [c for c in combos if len(set(c)&set(dt)) == 3]

        # 【修复】和值与合尾范围过滤
        hz_set = parse_hezhi_range(hezhi)
        hw_set = parse_nums(hewei)
        if hz_set: combos = [c for c in combos if sum(c) in hz_set]
        if hw_set: combos = [c for c in combos if (sum(c) % 10) in hw_set]

        # 提取组选
        group_combos = set()
        for c in combos: group_combos.add(tuple(sorted(c)))
        if kb or ks or kg:
            all_kills = set(kb + ks + kg)
            group_combos = [c for c in group_combos if not any(x in all_kills for x in c)]
        else: group_combos = list(group_combos)
        group_combos.sort(key=lambda x: (x[0], x[1], x[2]))
        
        st.subheader("🔥 收口结果")
        col_r1, col_r2 = st.columns([1, 1])
        with col_r1:
            st.markdown(f"#### 🎲 纯组选（{len(group_combos)} 注）")
            if group_combos:
                group_str = [f"{c[0]}{c[1]}{c[2]}" for c in group_combos]
                st.write(" ".join([f"`{x}`" for x in group_str[:100]]))
                if len(group_str) > 100: st.caption("(仅展示前 100 注)")
            else: st.write("无符合条件的组选。")
        with col_r2:
            st.markdown(f"#### 💠 直选大底（{len(combos)} 注）")
            if combos:
                final_list = [f"{c[0]}{c[1]}{c[2]}" for c in combos]
                st.write(" ".join([f"`{x}`" for x in final_list[:100]]))
                if len(final_list) > 100: st.caption("(仅展示前 100 注)")
            else: st.write("无符合条件的直选。")

with tab2:
    st.write("点击下方按钮，回测最近 20 期在“综合”模式下的命中率。")
    if st.button("开始回测 20 期", type="primary"):
        hit_b, hit_s, hit_g, hit_pool, total = 0, 0, 0, 0, 0
        for i in range(max(30, len(records) - 21), len(records) - 1):
            row = records[i]; actual = records[i+1]
            res = run_analysis(records[:i+1], False, 'all')
            b_c, s_c, g_c, g_pool = res[0], res[1], res[2], res[3]
            
            if actual['bai'] in b_c: hit_b += 1
            if actual['shi'] in s_c: hit_s += 1
            if actual['ge'] in g_c: hit_g += 1
            if actual['bai'] in g_pool and actual['shi'] in g_pool and actual['ge'] in g_pool: hit_pool += 1
            total += 1
            
        st.success("回测完成！")
        st.write(f"🔍 **近 {total} 期回测结果 [综合模式]：**")
        st.write(f"- 百位命中：**{hit_b}** 次")
        st.write(f"- 十位命中：**{hit_s}** 次")
        st.write(f"- 个位命中：**{hit_g}** 次")
        st.write(f"- 核心池全中（圈中）：**{hit_pool}/{total}** 次 ({(hit_pool/total)*100:.1f}%)")
