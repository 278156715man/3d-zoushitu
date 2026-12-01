import streamlit as st
import pandas as pd
import re
import itertools
from collections import Counter

# ==================== 页面设置 ====================
st.set_page_config(page_title="3D 智能预测", page_icon="🎯", layout="wide")
st.title("🎯 3D 3+1 定位法 (极客终极版)")
st.caption("V37.0 手机端完全体 | 包含共振和值/和尾与 AB 包星反推")

# ==================== 算法核心 ====================
def sister_numbers(n): return [(n - 1) % 10, (n + 1) % 10]
def cousin_numbers(n): return [(n - 2) % 10, (n + 2) % 10]

def same_road(n):
    road_0 = [0, 3, 6, 9]; road_1 = [1, 4, 7]; road_2 = [2, 5, 8]
    if n in road_0: return road_0
    if n in road_1: return road_1
    if n in road_2: return road_2
    return [n]

def next_number_history(series, target):
    nums = []
    for i in range(len(series) - 1):
        if series[i] == target: nums.append(series[i + 1])
    return nums

def parallelogram_position(series):
    if len(series) < 3: return None, []
    A = series[-1]; edges = sister_numbers(A); best = None
    for B in edges:
        hist_next = next_number_history(series[:-1], B)
        if not hist_next: continue
        C = hist_next[-1]; diff = (C - B) % 10; X = (A + diff) % 10
        if best is None or abs(diff) <= abs((best[2] - best[1]) % 10): best = (B, C, X)
    if best is None: return None, []
    B, C, X = best
    return X, [A, B, C, X]

def detect_equidistant_hot(series):
    hints = []
    if len(series) < 10: return hints
    latest = series[-1]
    for interval in [1, 2, 3, 4, 5]:
        if len(series) > interval * 2 and latest == series[-1-interval] and latest == series[-1-interval*2]:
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

def four_charts_candidates(series, top_n=4, pair_hints=None, group_hints=None, lianjin_hints=None, intl_hints=None, next_hints=None, is_ten_day=False, companion_hints=None, hot_hints=None, package_hints=None, resonance_hints=None):
    latest = series[-1]
    votes = {}; hit_counts = Counter()
    
    def add(nums, weight=1, name=""):
        for n in nums:
            votes[n] = votes.get(n, 0) + weight
            if name: hit_counts[n] += 1

    add(sister_numbers(latest), 3, "边号")
    add(cousin_numbers(latest), 2, "表亲")
    add(same_road(latest), 3.5 if is_ten_day else 1.5, "同路")
    if is_ten_day: add([latest], 2.5, "重号")
    
    hn = next_number_history(series[:-1], latest)
    if hn: add([hn[-1]], 2, "下号")
    px, _ = parallelogram_position(series)
    if px is not None: add([px], 3, "平四")
    
    if q_hints := detect_quad_vertices(series): add(q_hints, 3.5, "四顶点")
    if bs_hints := detect_big_small_alternation(series): add(bs_hints, 3.5, "交替")
    if companion_hints: add(companion_hints, 4, "结伴")
    if hot_hints: add(hot_hints, 5, "热号")
    if package_hints: add(package_hints, 4.5, "打包")
    if pair_hints: add(pair_hints, 2.5, "对子")
    if group_hints: add(group_hints, 3.5, "集团")
    if lianjin_hints: add(lianjin_hints, 3.5, "连襟")
    if intl_hints: add(intl_hints, 4, "流水")
    if next_hints: add(next_hints, 3.5, "映射")
    if resonance_hints: add(resonance_hints, 5, "共振")

    for n, count in hit_counts.items():
        if count >= 3: votes[n] += 5
    for n in list(votes.keys()):
        if check_cold_number(series, n): votes[n] *= 0.2

    return [n for n, _ in sorted(votes.items(), key=lambda x: -x[1])[:top_n]]

# 补充缺失的探测器（防止报错）
def detect_pair_patterns(*args): return {'bai': [], 'shi': [], 'ge': []}
def detect_lianjin_patterns(*args): return {'bai': [], 'shi': [], 'ge': []}
def detect_international_flow(*args): return {'bai': [], 'shi': [], 'ge': []}
def detect_next_number_mapping(*args): return {'bai': [], 'shi': [], 'ge': []}
def detect_group_patterns(*args): return []

# ==================== 和值/和尾探测 ====================
def sum_tail_from_last(last_g):
    tail = (last_g + 1) % 10
    return tail, sister_numbers(tail)

def detect_tail_resonance(history_sums, mode='all'):
    if not history_sums: return []
    tails = [s % 10 for s in history_sums]
    if mode == 'even': tails = tails[1::2]
    elif mode == 'odd': tails = tails[0::2]
    if len(tails) < 5: return []
    
    recent = tails[-10:]; last_tail = recent[-1]
    resonance_scores = Counter()
    
    for t in sister_numbers(last_tail): resonance_scores[t] += 1
    for t in cousin_numbers(last_tail): resonance_scores[t] += 1
    for t in same_road(last_tail): resonance_scores[t] += 1
    
    if mode.startswith('ten_day_'): resonance_scores[last_tail] += 3
    
    top_tails = [t for t, score in resonance_scores.most_common(3)]
    return top_tails

def detect_sum_value_advanced(history_sums, mode='all'):
    if not history_sums: return []
    sums = history_sums
    if mode == 'even': sums = sums[1::2]
    elif mode == 'odd': sums = sums[0::2]
    if len(sums) < 5: return []
    
    recent = sums[-10:]
    candidates = []
    
    if len(recent) >= 3:
        a, b, c = recent[-3], recent[-2], recent[-1]
        if a + 1 == b and b + 1 == c: candidates.append(c + 1)
        elif a - 1 == b and b - 1 == c: candidates.append(c - 1)
            
    if len(recent) >= 4:
        for i in range(len(recent)-3):
            p1, p2, p3 = recent[i], recent[i+1], recent[i+2]
            diff = p2 - p1
            if abs(diff) >= 2:
                p4 = p3 + diff
                if 0 <= p4 <= 27: candidates.append(p4)
                    
    if recent: candidates.extend(sister_numbers(recent[-1]))
    
    counter = Counter(candidates)
    top_vertices = [s for s, c in counter.items() if c >= 2 and 0 <= s <= 27]
    if not top_vertices: top_vertices = [s for s, c in counter.most_common(3) if 0 <= s <= 27]
    return top_vertices

# ==================== 侧边栏：数据管理 ====================
with st.sidebar:
    st.header("📁 数据管理")
    uploaded_file = st.file_uploader("上传 Excel/CSV", type=['xlsx', 'csv'])
    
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
                df = df.sort_values('issue').reset_index(drop=True)
                st.success(f"成功加载 {len(df)} 期数据！")
            else:
                st.error("表格格式不匹配，请确保包含期号、百位、十位、个位。")
                df = pd.DataFrame()
        except Exception as e:
            st.error(f"读取错误: {e}")
            df = pd.DataFrame()
    else:
        df = pd.DataFrame()
        st.info("请先上传历史数据文件。")

    st.markdown("---")
    st.subheader("📝 人工录入最新期")
    new_issue = st.text_input("期号 (如 2026319)", "")
    new_num = st.text_input("开奖号 (如 567)", "")
    
    if st.button("➕ 追加数据", use_container_width=True):
        if len(new_num) == 3 and new_issue and not df.empty:
            new_row = pd.DataFrame({'issue': [new_issue], 'bai': [int(new_num[0])], 'shi': [int(new_num[1])], 'ge': [int(new_num[2])]})
            df = pd.concat([df, new_row], ignore_index=True).drop_duplicates(subset=['issue']).sort_values('issue').reset_index(drop=True)
            st.success(f"已追加 {new_issue} 期！")
            st.session_state['data_ready'] = df

if 'data_ready' in st.session_state:
    df = st.session_state['data_ready']

# ==================== 主界面 ====================
if not df.empty:
    records = df.to_dict('records')
    latest = records[-1]
    st.write(f"📊 **当前数据：** {len(records)} 期 | **最新：** `{latest['issue']} 开 {latest['bai']}{latest['shi']}{latest['ge']}`")
    
    # 🔥 模式选择区
    st.markdown("### 分析模式选择")
    col_m1, col_m2 = st.columns([3, 1])
    with col_m1:
        mode = st.radio("请选择走势类型：", ["综合", "单期", "双期", "十天一选(尾)"], horizontal=True)
    with col_m2:
        ten_tail = st.selectbox("十天一选尾数", [str(i) for i in range(10)]) if mode == "十天一选(尾)" else None

    with st.expander("⚙️ 点击展开：高级过滤与杀号", expanded=True):
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            dantuo = st.text_input("定胆 (逗号分隔)", "", help="输入0-3个胆码")
            dantuo_mode = st.selectbox("定胆命中模式", ["全部包含", "不限", "至少中1个"])
        with col2:
            hezhi = st.text_input("和值范围 (如 9-18)", "")
            hewei = st.text_input("合尾 (如 1,4,7)", "")
        with col3:
            kill_b = st.text_input("杀百位", "")
            kill_s = st.text_input("杀十位", "")
        with col4:
            kill_g = st.text_input("杀个位", "")
            baoxing = st.text_input("包星 (如 3,*,8)", "")

    if st.button("🚀 开始预测与过滤", use_container_width=True, type="primary"):
        if mode == "单期": window = [r for r in records if int(str(r['issue'])[-1]) % 2 != 0]
        elif mode == "双期": window = [r for r in records if int(str(r['issue'])[-1]) % 2 == 0]
        elif mode == "十天一选(尾)": window = [r for r in records if str(r['issue'])[-1] == ten_tail]
        else: window = records
        
        is_ten = mode.startswith("十天")
        series_b = [r['bai'] for r in window]
        series_s = [r['shi'] for r in window]
        series_g = [r['ge'] for r in window]
        history_sums = [r['bai'] + r['shi'] + r['ge'] for r in window]
        
        # 1. 基础定位
        bai_c = four_charts_candidates(series_b, is_ten_day=is_ten)
        shi_c = four_charts_candidates(series_s, is_ten_day=is_ten)
        ge_c = four_charts_candidates(series_g, is_ten_day=is_ten)
        group_pool = sorted(list(set(bai_c + shi_c + ge_c)))
        
        st.subheader("🎯 四张图综合定位")
        st.info(f"**百位：** {bai_c} \n\n**十位：** {shi_c} \n\n**个位：** {ge_c}")
        st.success(f"**核心池：** {group_pool} (共 {len(group_pool)} 码)")
        
        # 2. 提取和尾与和值
        mode_key = 'odd' if mode == '单期' else 'even' if mode == '双期' else f'ten_day_{ten_tail}' if mode == '十天一选(尾)' else 'all'
        tail_targets = detect_tail_resonance(history_sums, mode_key)
        sum_targets = detect_sum_value_advanced(history_sums, mode_key)
        
        st.markdown("### ⚡ 降维打击与终极交叉验证")
        st.write(f"**和尾多重形态共振锁定：** `{tail_targets}`")
        st.write(f"**射线交汇锁定顶点和值：** `{sum_targets}`")
        
        # 交叉验证
        cross_hits = [s for s in sum_targets if (s % 10) in tail_targets]
        if cross_hits:
            st.error(f"🔥🔥 **终极交叉验证命中** 🔥🔥 黄金和值为：`{cross_hits}`")
        else:
            st.warning("⚠️ 当前和值与和尾未形成交叉共振，建议轻仓。")

        # 3. 实战定二抓一 (AB方案)
        st.markdown("### 💡 实战定二抓一（包星）与反推")
        if len(bai_c) >= 2 and len(ge_c) >= 2:
            b1, g1 = bai_c[0], ge_c[0]
            b2, s1 = bai_c[1], shi_c[0]
            
            # 找反推
            found = False
            if sum_targets:
                for core_sum in sum_targets:
                    cal_shi = core_sum - b1 - g1
                    if 0 <= cal_shi <= 9:
                        st.write(f"🔮 **方案A反推**：假设和值为 `{core_sum}`，百位定 `{b1}`，个位定 `{g1}` ➡️ 十位必为：**`{cal_shi}`**")
                        found = True
                        break
                if not found:
                    st.write("⚠️ 方案A当前无法完美反推，建议换号。")
            
            st.write(f"👉 **系统推荐极简包星方案：**")
            st.write(f"方案A（百`{b1}` + 个`{g1}`） 或 方案B（百`{b2}` + 十`{s1}`）")

        # 4. 生成大底并过滤
        combos = list(itertools.product(group_pool, repeat=3))
        
        def parse_nums(s): return [int(x) for x in re.findall(r'\d', s)]
        kb, ks, kg = parse_nums(kill_b), parse_nums(kill_s), parse_nums(kill_g)
        if kb: combos = [c for c in combos if c[0] not in kb]
        if ks: combos = [c for c in combos if c[1] not in ks]
        if kg: combos = [c for c in combos if c[2] not in kg]
        
        if baoxing:
            try:
                pats = baoxing.replace('，', ',').split(',')
                def match_bx(c):
                    for p in pats:
                        if p == "*": continue
                        p = p.strip()
                        if len(p) == 3 and (p[0] == '*' or int(p[0]) == c[0]) and (p[1] == '*' or int(p[1]) == c[1]) and (p[2] == '*' or int(p[2]) == c[2]):
                            return True
                    return False
                combos = [c for c in combos if match_bx(c)]
            except Exception as e: st.error(f"包星解析失败: {e}")
            
        dt = parse_nums(dantuo)
        if dt:
            if dantuo_mode == "全部包含": combos = [c for c in combos if set(dt).issubset(set(c))]
            elif dantuo_mode == "至少中1个": combos = [c for c in combos if len(set(c)&set(dt))>=1]
            
        final_list = [f"{c[0]}{c[1]}{c[2]}" for c in combos]
        
        st.subheader("🔥 收口结果")
        st.write(f"经过所有条件过滤，剩余 **{len(final_list)}** 注直选：")
        st.write(" ".join([f"`{x}`" for x in final_list[:200]]))
        if len(final_list) > 200: st.caption("(仅展示前 200 注)")
else:
    st.info("👈 请先在左侧上传历史数据，或手动录入最新期数据。")
