import streamlit as st
import pandas as pd
import re
import itertools
from collections import Counter
import io

# ==================== 页面设置 ====================
st.set_page_config(page_title="3D 智能预测", page_icon="🎯", layout="wide")
st.title("🎯 3D 3+1 定位法 (终极完全体)")
st.caption("V58.0 | 全量算法 + 多组双飞 + 杀两码组合 + 多维回测 + 复盘库")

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
            if (h_s in set1 and h_g in set1) or (h_s in set2 and h_g in set2):
                if (next_s in set1 and next_g in set1) or (next_s in set2 and next_g in set2):
                    if (latest_s in set1 and latest_g in set1): hints['shi'].extend(list(set2)); hints['ge'].extend(list(set2))
                    elif (latest_s in set2 and latest_g in set2): hints['shi'].extend(list(set1)); hints['ge'].extend(list(set1))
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
        if series_s[i] == series_s[-1] or series_g[i] == series_g[-1]:
            pair_preds['shi'].append((series_s[-1] + (series_s[i+1] - series_s[i])) % 10)
            pair_preds['ge'].append((series_g[-1] + (series_g[i+1] - series_g[i])) % 10)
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
        weights = {'companion': 4.0, 'package': 4.5, 'hot': 5.0, 'lianjin': 3.5, 'intl': 4.0, 'next_num': 3.5, 'group': 3.5, 'pair': 2.5, 'resonance': 5.0}
        for k, v in hints_dict.items():
            if v: add(v, weights.get(k, 3.5), k)
            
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

# ==================== 内置数据 (319期) ====================
@st.cache_data
def load_builtin_data():
    raw = "2026001,2,9,8|2026002,5,2,0|2026003,6,0,1|2026004,0,1,9|2026005,4,7,6|2026006,2,4,4|2026007,3,5,3|2026008,2,5,2|2026009,2,6,5|2026010,6,6,7|2026011,6,4,7|2026012,2,4,1|2026013,5,1,3|2026014,0,5,0|2026015,5,3,2|2026016,5,8,2|2026017,9,4,5|2026018,4,9,4|2026019,2,2,3|2026020,6,7,6|2026021,5,5,9|2026022,6,7,8|2026023,7,8,4|2026024,9,1,1|2026025,0,2,9|2026026,0,9,9|2026027,1,2,6|2026028,2,7,0|2026029,0,0,3|2026030,1,3,4|2026031,1,4,2|2026032,4,5,2|2026033,1,1,9|2026034,0,5,2|2026035,2,1,3|2026036,7,6,2|2026037,4,2,0|2026038,4,6,7|2026039,4,5,0|2026040,4,2,5|2026041,9,0,1|2026042,8,5,4|2026043,7,6,5|2026044,5,8,9|2026045,1,8,1|2026046,2,9,1|2026047,9,3,6|2026048,6,1,2|2026049,1,1,0|2026050,6,8,9|2026051,3,0,2|2026052,2,7,7|2026053,7,5,5|2026054,2,1,7|2026055,1,0,7|2026056,4,7,7|2026057,2,6,4|2026058,5,4,3|2026059,7,9,4|2026060,9,4,3|2026061,4,2,9|2026062,2,9,4|2026063,5,1,7|2026064,6,0,4|2026065,0,5,7|2026066,9,3,4|2026067,6,9,5|2026068,7,0,6|2026069,9,0,8|2026070,4,8,4|2026071,2,6,1|2026072,2,4,5|2026073,5,0,4|2026074,4,8,7|2026075,8,1,6|2026076,8,6,3|2026077,1,1,2|2026078,0,4,9|2026079,2,3,3|2026080,8,0,2|2026081,8,2,7|2026082,9,4,2|2026083,5,0,6|2026084,4,5,6|2026085,1,1,8|2026086,3,8,2|2026087,9,1,1|2026088,6,0,8|2026089,9,2,2|2026090,8,1,6|2026091,5,3,7|2026092,8,7,0|2026093,5,1,8|2026094,4,1,8|2026095,0,2,2|2026096,6,8,9|2026097,8,1,8|2026098,5,1,3|2026099,8,7,7|2026100,4,1,4|2026101,5,8,4|2026102,4,2,0|2026103,6,6,1|2026104,4,8,2|2026105,6,3,1|2026106,9,2,8|2026107,2,7,8|2026108,6,7,1|2026109,1,9,5|2026110,3,7,9|2026111,8,6,3|2026112,0,6,5|2026113,0,4,0|2026114,8,6,4|2026115,5,8,1|2026116,0,2,0|2026117,4,1,1|2026118,1,3,2|2026119,1,1,2|2026120,7,3,4|2026121,3,9,3|2026122,3,4,6|2026123,2,0,0|2026124,2,8,0|2026125,9,5,4|2026126,8,4,6|2026127,7,0,0|2026128,7,7,6|2026129,0,2,3|2026130,2,6,7|2026131,5,9,8|2026132,7,5,6|2026133,0,8,0|2026134,6,5,4|2026135,4,8,7|2026136,8,8,9|2026137,1,6,5|2026138,7,9,0|2026139,2,8,6|2026140,2,8,5|2026141,3,9,7|2026142,8,9,4|2026143,3,7,6|2026144,7,2,6|2026145,2,7,9|2026146,4,6,4|2026147,7,1,2|2026148,4,0,8|2026149,6,9,6|2026150,7,2,0|2026151,6,3,1|2026152,2,2,0|2026153,8,8,7|2026154,3,7,7|2026155,4,0,9|2026156,1,6,2|2026157,3,2,7|2026158,1,7,8|2026159,9,9,5|2026160,3,3,2|2026161,5,2,9|2026162,5,8,5|2026163,5,3,7|2026164,6,9,0|2026165,4,2,4|2026166,9,0,0|2026167,6,3,1|2026168,1,3,0|2026169,8,3,2|2026170,8,0,5|2026171,1,3,4|2026172,4,4,5|2026173,6,7,7|2026174,6,1,8|2026175,4,2,1|2026176,2,6,9|2026177,8,0,8|2026178,2,6,6|2026179,9,9,3|2026180,5,2,0|2026181,8,1,8|2026182,6,6,2|2026183,9,2,3|2026184,9,0,2|2026185,3,9,7|2026186,0,4,5|2026187,0,2,3|2026188,9,6,9|2026189,5,5,8|2026190,0,2,6|2026191,9,0,6|2026192,4,2,5|2026193,2,5,4|2026194,2,8,3|2026195,2,7,5|2026196,4,1,9|2026197,2,3,2|2026198,6,8,5|2026199,5,9,1|2026200,9,1,2|2026201,3,2,1|2026202,9,8,8|2026203,4,3,5|2026204,9,7,8|2026205,8,1,4|2026206,9,4,2|2026207,4,1,5|2026208,6,3,2|2026209,2,8,9|2026210,7,5,5|2026211,7,0,8|2026212,5,6,1|2026213,8,7,2|2026214,5,4,5|2026215,1,7,2|2026216,9,3,5|2026217,8,8,2|2026218,3,8,2|2026219,2,2,5|2026220,3,7,3|2026221,2,9,6|2026222,3,8,0|2026223,9,4,8|2026224,8,6,2|2026225,5,5,5|2026226,8,5,1|2026227,5,2,2|2026228,3,9,9|2026229,8,2,8|2026230,0,6,6|2026231,7,3,3|2026232,6,5,8|2026233,9,7,0|2026234,6,9,5|2026235,2,1,9|2026236,0,4,7|2026237,8,5,4|2026238,8,9,9|2026239,0,0,2|2026240,9,8,1|2026241,0,0,2|2026242,5,5,5|2026243,2,1,9|2026244,6,5,4|2026245,5,4,9|2026246,9,8,2|2026247,6,0,9|2026248,8,7,6|2026249,6,8,9|2026250,9,5,4|2026251,7,7,7|2026252,0,9,2|2026253,0,3,4|2026254,8,5,0|2026255,6,9,9|2026256,0,5,1|2026257,4,8,6|2026258,6,3,5|2026259,7,3,1|2026260,6,1,9|2026261,5,1,1|2026262,3,4,7|2026263,9,8,7|2026264,1,1,9|2026265,1,6,1|2026266,3,4,6|2026267,8,5,7|2026268,8,9,0|2026269,3,4,1|2026270,0,8,4|2026271,2,8,0|2026272,0,1,5|2026273,9,0,2|2026274,8,2,3|2026275,2,8,7|2026276,9,6,0|2026277,5,6,8|2026278,6,6,6|2026279,7,9,1|2026280,4,3,5|2026281,8,1,3|2026282,3,0,0|2026283,2,0,2|2026284,1,7,6|2026285,9,3,2|2026286,1,9,2|2026287,1,2,1|2026288,6,1,2|2026289,8,4,3|2026290,7,3,5|2026291,0,8,6|2026292,9,9,3|2026293,1,8,5|2026294,2,6,1|2026295,7,4,1|2026296,9,0,7|2026297,1,2,3|2026298,0,8,5|2026299,3,8,2|2026300,1,9,0|2026301,8,4,9|2026302,4,2,8|2026303,0,6,9|2026304,8,2,3|2026305,2,0,0|2026306,4,3,2|2026307,6,0,1|2026308,0,4,1|2026309,1,5,6|2026310,3,1,8|2026311,8,1,5|2026312,4,0,8|2026313,3,4,6|2026314,5,8,4|2026315,7,6,6|2026316,1,4,5|2026317,3,0,0|2026318,2,2,6|2026319,5,6,7|2026320,3,8,7|2026321,0,8,9|2026322,7,8,4|2026323,6,8,3|2026324,2,2,3"
    data_list = []
    for item in raw.split('|'):
        parts = item.split(',')
        data_list.append({'issue': parts[0], 'bai': int(parts[1]), 'shi': int(parts[2]), 'ge': int(parts[3])})
    return pd.DataFrame(data_list)

# ==================== 侧边栏：数据管理 ====================
with st.sidebar:
    st.header("📡 论坛大神数据监控")
    master_kill_b = st.text_input("大神百位杀码 (如 3,7)", "")
    master_fix5_b = st.text_input("大神百位定5码 (如 02468)", "")
    master_dantuo = st.text_input("大神双胆 (如 1,5)", "")
    if master_kill_b or master_fix5_b or master_dantuo: st.success("✅ 外部条件已同步生效")

    st.markdown("---")
    custom_pool = st.text_input("🎯 强制指定核心池 (如 023)", help="填了这里，程序大底就只用这几个数字生成；不填则用AI算出的核心池。")

    st.markdown("---")
    st.header("📁 基础数据管理")
    uploaded_file = st.file_uploader("上传您的 Excel/CSV (覆盖内置)", type=['xlsx', 'csv'])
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

    new_issue = st.text_input("手工录入最新期号", "")
    new_num = st.text_input("手工录入开奖号", "")
    if st.button("➕ 追加", use_container_width=True):
        if len(new_num) == 3 and new_issue:
            new_row = pd.DataFrame({'issue': [new_issue], 'bai': [int(new_num[0])], 'shi': [int(new_num[1])], 'ge': [int(new_num[2])]})
            current_df = st.session_state.get('data_ready', load_builtin_data())
            st.session_state['data_ready'] = pd.concat([current_df, new_row], ignore_index=True).drop_duplicates(subset=['issue']).sort_values('issue').reset_index(drop=True)
            st.success(f"已追加！")

# 初始化 session_state
if 'data_ready' not in st.session_state: st.session_state['data_ready'] = load_builtin_data()
if 'history_records' not in st.session_state: st.session_state['history_records'] = []
if 'current_result' not in st.session_state: st.session_state['current_result'] = None

df = st.session_state['data_ready']

# ==================== 主界面 ====================
records = df.to_dict('records')
latest = records[-1]
st.write(f"📊 **当前数据：** {len(records)} 期 | **最新：** `{latest['issue']} 开 {latest['bai']}{latest['shi']}{latest['ge']}`")

st.markdown("### 分析模式")
col_m1, col_m2 = st.columns([3, 1])
with col_m1: mode = st.radio("走势类型：", ["综合", "单期", "双期", "十天一选(尾)"], horizontal=True)
with col_m2: ten_tail = st.selectbox("十天一选尾数", [str(i) for i in range(10)]) if mode == "十天一选(尾)" else None

with st.expander("🎯 号码胆组精准过滤 (支持去重与范围)", expanded=False):
    selected_nums = st.multiselect("点击选择号码胆组:", options=list(range(10)), default=[])
    col_t1, col_t2 = st.columns([2, 1])
    with col_t1: hit_range = st.slider("允许命中的个数范围 (最少 - 最多):", min_value=0, max_value=3, value=(1, 1))
    with col_t2: unique_only = st.checkbox("重复算1个 (去重)", value=True)

with st.expander("🕊️ 双飞必下 (支持多组并集)", expanded=False):
    shuangfei = st.text_input("输入双飞数字 (如 03, 04, 12)", "")
    st.caption("解释：只要开奖号同时包含其中【任意一组】数字，即算命中。多组用逗号隔开。")

with st.expander("💀 杀两码组合 (杀双飞=01)", expanded=False):
    sha_liangma = st.text_input("输入杀两码组合 (如 31,83,71)", "")
    st.caption("解释：只要开奖号同时包含其中【任意一组】这两个数字，直接杀掉。")

with st.expander("⚙️ 杀号与辅助过滤", expanded=True):
    st.markdown("**【定位杀号】** (精准到位置)")
    col_k1, col_k2, col_k3 = st.columns(3)
    with col_k1: kill_b = st.text_input("杀百位", "")
    with col_k2: kill_s = st.text_input("杀十位", "")
    with col_k3: kill_g = st.text_input("杀个位", "")
    
    st.markdown("**【全局通杀】** (不论位置，包含即杀)")
    kill_all = st.text_input("输入通杀数字 (如 0,9)", "")
    
    st.markdown("**【其他过滤】**")
    col_o1, col_o2, col_o3, col_o4 = st.columns(4)
    with col_o1: hezhi = st.text_input("和值范围 (如 9-18)", "")
    with col_o2: hewei = st.text_input("合尾 (如 1,4,7)", "")
    with col_o3: kuadu = st.text_input("跨度范围 (如 3-7)", "")
    with col_o4: baoxing = st.text_input("包星 (如 3,*,8)", "")

def run_analysis(window, is_ten, mode_key):
    series_b = [r['bai'] for r in window]; series_s = [r['shi'] for r in window]; series_g = [r['ge'] for r in window]
    history_sums = [r['bai'] + r['shi'] + r['ge'] for r in window]
    
    companion_hints = detect_companion_numbers(series_b, series_s, series_g)
    package_hints = detect_package_numbers(series_b, series_s, series_g)
    lianjin_hints = detect_lianjin_patterns(series_b, series_s, series_g)
    intl_hints = detect_international_flow(series_b, series_s, series_g)
    next_hints = detect_next_number_mapping(series_b, series_s, series_g)
    group_hints = detect_group_patterns([x for r in window[-5:] for x in [r['bai'], r['shi'], r['ge']]])
    pair_hints = detect_pair_patterns(series_b, series_s, series_g)
    
    hot_b = detect_equidistant_hot(series_b); hot_s = detect_equidistant_hot(series_s); hot_g = detect_equidistant_hot(series_g)
    
    resonance_hints = {'bai': [], 'shi': [], 'ge': []}
    if mode_key == 'all':
        odd_win = [r for r in window if int(str(r['issue'])[-1]) % 2 != 0]
        even_win = [r for r in window if int(str(r['issue'])[-1]) % 2 == 0]
        if len(odd_win) >= 10 and len(even_win) >= 10:
            odd_recent = [r['bai'] for r in odd_win[-3:]] + [r['shi'] for r in odd_win[-3:]] + [r['ge'] for r in odd_win[-3:]]
            even_recent = [r['bai'] for r in even_win[-3:]] + [r['shi'] for r in even_win[-3:]] + [r['ge'] for r in even_win[-3:]]
            common_nums = list(set(odd_recent).intersection(set(even_recent)))
            resonance_hints['bai'] = common_nums; resonance_hints['shi'] = common_nums; resonance_hints['ge'] = common_nums

    hints_b = {'companion': companion_hints, 'package': package_hints, 'hot': hot_b, 'lianjin': lianjin_hints['bai'], 'intl': intl_hints['bai'], 'next_num': next_hints['bai'], 'group': group_hints, 'pair': pair_hints['bai'], 'resonance': resonance_hints['bai']}
    hints_s = {'companion': companion_hints, 'package': package_hints, 'hot': hot_s, 'lianjin': lianjin_hints['shi'], 'intl': intl_hints['shi'], 'next_num': next_hints['shi'], 'group': group_hints, 'pair': pair_hints['shi'], 'resonance': resonance_hints['shi']}
    hints_g = {'companion': companion_hints, 'package': package_hints, 'hot': hot_g, 'lianjin': lianjin_hints['ge'], 'intl': intl_hints['ge'], 'next_num': next_hints['ge'], 'group': group_hints, 'pair': pair_hints['ge'], 'resonance': resonance_hints['ge']}
    
    bai_c = four_charts_candidates(series_b, is_ten_day=is_ten, hints_dict=hints_b)
    shi_c = four_charts_candidates(series_s, is_ten_day=is_ten, hints_dict=hints_s)
    ge_c = four_charts_candidates(series_g, is_ten_day=is_ten, hints_dict=hints_g)
    
    # 核心池逻辑：如果指定了就用指定的，否则用AI的
    if custom_pool.strip():
        group_pool = sorted(list(set(parse_nums(custom_pool))))
    else:
        group_pool = sorted(list(set(bai_c + shi_c + ge_c)))
    
    tail_targets = detect_tail_resonance(history_sums, mode_key)
    sum_targets = detect_sum_value_advanced(history_sums, mode_key)
    cross_hits = [s for s in sum_targets if (s % 10) in tail_targets]
    
    return bai_c, shi_c, ge_c, group_pool, tail_targets, sum_targets, cross_hits

tab1, tab2, tab3 = st.tabs(["🚀 本期预测", "🔍 多维全模式回测", "📚 预测复盘库"])

with tab1:
    if st.button("🚀 开始融合预测", use_container_width=True, type="primary"):
        if mode == "单期": window = [r for r in records if int(str(r['issue'])[-1]) % 2 != 0]
        elif mode == "双期": window = [r for r in records if int(str(r['issue'])[-1]) % 2 == 0]
        elif mode == "十天一选(尾)": window = [r for r in records if str(r['issue'])[-1] == ten_tail]
        else: window = records
        
        is_ten = mode.startswith("十天")
        mode_key = 'odd' if mode == '单期' else 'even' if mode == '双期' else f'ten_day_{ten_tail}' if mode == '十天一选(尾)' else 'all'
        
        bai_c, shi_c, ge_c, group_pool, tail_targets, sum_targets, cross_hits = run_analysis(window, is_ten, mode_key)
        
        # 基础过滤计算
        combos = list(itertools.product(group_pool, repeat=3))
        if master_kill_b:
            mk = parse_nums(master_kill_b); combos = [c for c in combos if c[0] not in mk]
        if master_fix5_b:
            mf = parse_nums(master_fix5_b); combos = [c for c in combos if c[0] in mf]
        if master_dantuo:
            md = parse_nums(master_dantuo); combos = [c for c in combos if len(set(c) & set(md)) >= 1]
        
        if selected_nums:
            target_set = set(selected_nums); new_combos = []
            min_hit, max_hit = hit_range
            for c in combos:
                actual_hit = len(set(c) & target_set) if unique_only else sum(1 for x in c if x in target_set)
                if min_hit <= actual_hit <= max_hit: new_combos.append(c)
            combos = new_combos

        # 双飞必下过滤 (多组并集)
        if shuangfei.strip():
            sf_groups = re.split(r'[,，\s]+', shuangfei.strip())
            valid_pairs = []
            for group in sf_groups:
                nums = parse_nums(group)
                if len(nums) == 2:
                    valid_pairs.append(nums)
            
            if valid_pairs:
                before = len(combos)
                new_combos = []
                for c in combos:
                    for pair in valid_pairs:
                        if set(pair).issubset(set(c)):
                            new_combos.append(c)
                            break 
                combos = new_combos
                st.write(f"🕊️ **双飞必下 (多组并集)** `{valid_pairs}`：剔除 {before - len(combos)} 注，剩余 {len(combos)} 注")
            else:
                st.error("双飞格式错误！请输入如 `03,04` 或 `0,3`")

        # ==================== 杀两码组合 (杀双飞) ====================
        if sha_liangma.strip():
            sf_groups = re.split(r'[,，\s]+', sha_liangma.strip())
            valid_pairs = []
            for group in sf_groups:
                nums = parse_nums(group)
                if len(nums) == 2:
                    valid_pairs.append(nums)
            
            if valid_pairs:
                before = len(combos)
                new_combos = []
                for c in combos:
                    hit_kill = False
                    for pair in valid_pairs:
                        if set(pair).issubset(set(c)):
                            hit_kill = True
                            break
                    if not hit_kill:
                        new_combos.append(c)
                combos = new_combos
                st.write(f"💀 **杀两码组合** `{valid_pairs}`：剔除 {before - len(combos)} 注，剩余 {len(combos)} 注")
        # ==========================================================

        kb, ks, kg = parse_nums(kill_b), parse_nums(kill_s), parse_nums(kill_g)
        if kb: combos = [c for c in combos if c[0] not in kb]
        if ks: combos = [c for c in combos if c[1] not in ks]
        if kg: combos = [c for c in combos if c[2] not in kg]
        
        ka = parse_nums(kill_all)
        if ka: combos = [c for c in combos if not any(x in ka for x in c)]
            
        hz_set = parse_hezhi_range(hezhi); hw_set = parse_nums(hewei)
        if hz_set: combos = [c for c in combos if sum(c) in hz_set]
        if hw_set: combos = [c for c in combos if (sum(c) % 10) in hw_set]
        
        kd_set = parse_hezhi_range(kuadu)
        if kd_set: combos = [c for c in combos if (max(c) - min(c)) in kd_set]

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

        group_combos = sorted(list(set(tuple(sorted(c)) for c in combos)), key=lambda x: (x[0], x[1], x[2]))
        
        st.session_state['current_result'] = {
            'last': latest, 'mode': mode, 'bai_c': bai_c, 'shi_c': shi_c, 'ge_c': ge_c,
            'group_pool': group_pool, 'tail_targets': tail_targets, 'sum_targets': sum_targets, 
            'cross_hits': cross_hits, 'group_combos': group_combos, 'combos': combos
        }
        
    if st.session_state['current_result'] is not None:
        res = st.session_state['current_result']
        
        st.subheader("🎯 四张图综合定位")
        st.info(f"**百位：** {res['bai_c']} | **十位：** {res['shi_c']} | **个位：** {res['ge_c']}")
        st.success(f"**核心池：** {res['group_pool']} (共 {len(res['group_pool'])} 码)")
        
        st.markdown("### ⚡ 降维打击与终极交叉验证")
        st.write(f"**和尾多重形态共振锁定：** `{res['tail_targets']}`")
        st.write(f"**射线交汇锁定顶点和值：** `{res['sum_targets']}`")
        if res['cross_hits']: st.error(f"🔥🔥 **终极交叉验证命中** 🔥🔥 黄金和值为：`{res['cross_hits']}`")
        else: st.warning("⚠️ 当前和值与和尾未形成交叉共振，建议轻仓。")

        st.markdown("### 💡 实战定二抓一（包星）与反推")
        if len(res['bai_c']) >= 2 and len(res['ge_c']) >= 2:
            b1, g1 = res['bai_c'][0], res['ge_c'][0]; b2, s1 = res['bai_c'][1], res['shi_c'][0]
            found = False
            if res['sum_targets']:
                for core_sum in res['sum_targets']:
                    cal_shi = core_sum - b1 - g1
                    if 0 <= cal_shi <= 9:
                        st.write(f"🔮 **方案A反推**：假设和值为 `{core_sum}`，百位定 `{b1}`，个位定 `{g1}` ➡️ 十位必为：**`{cal_shi}`**")
                        found = True; break
                if not found: st.write("⚠️ 方案A当前无法完美反推。")
            st.write(f"👉 **推荐包星方案：** 方案A（百`{b1}` + 个`{g1}`） 或 方案B（百`{b2}` + 十`{s1}`）")

        st.subheader("🔥 最终收口结果")
        col_r1, col_r2 = st.columns([1, 1])
        with col_r1:
            st.markdown(f"#### 🎲 纯组选（{len(res['group_combos'])} 注）")
            st.write(" ".join([f"`{c[0]}{c[1]}{c[2]}`" for c in res['group_combos'][:100]]))
            if len(res['group_combos']) > 100: st.caption("(仅展示前 100 注)")
        with col_r2:
            st.markdown(f"#### 💠 直选大底（{len(res['combos'])} 注）")
            st.write(" ".join([f"`{c[0]}{c[1]}{c[2]}`" for c in res['combos'][:100]]))
            if len(res['combos']) > 100: st.caption("(仅展示前 100 注)")

        if st.button("💾 保存本期预测结果到复盘库", type="secondary", use_container_width=True):
            save_data = {
                "预测时间": pd.Timestamp.now().strftime("%m-%d %H:%M"),
                "上期开奖": f"{res['last']['issue']}({res['last']['bai']}{res['last']['shi']}{res['last']['ge']})",
                "模式": res['mode'],
                "百位": str(res['bai_c']),
                "十位": str(res['shi_c']),
                "个位": str(res['ge_c']),
                "核心池": str(res['group_pool']),
                "共振和尾": str(res['tail_targets']),
                "和值": str(res['sum_targets']),
                "交叉验证": str(res['cross_hits']) if res['cross_hits'] else "无",
                "组选注数": len(res['group_combos']),
                "直选注数": len(res['combos'])
            }
            st.session_state['history_records'].append(save_data)
            st.toast('✅ 已成功保存至复盘库！', icon='🎉')
            st.rerun()

with tab2:
    st.write("点击下方按钮，系统会自动对比三种模式的【核心池】、【和尾预测】、【和值预测】命中率，帮您精准挑出今天该用哪个模式！")
    
    col_n1, col_n2 = st.columns([1, 2])
    with col_n1:
        n_periods = st.number_input("回测最近 N 期:", min_value=10, max_value=50, value=20, step=5)
    
    if st.button("🚀 开始全模式多维对比回测", type="primary", use_container_width=True):
        modes = ['综合', '单期', '双期']
        mode_keys = {'综合': 'all', '单期': 'odd', '双期': 'even'}
        
        # 扩展统计维度：核心池、和尾、和值
        results = {m: {'bai': 0, 'shi': 0, 'ge': 0, 'pool': 0, 'tail': 0, 'sum': 0, 'total': 0} for m in modes}
        details_for_table = []
        
        progress_bar = st.progress(0)
        total_steps = n_periods * len(modes)
        current_step = 0

        for i in range(max(30, len(records) - n_periods - 1), len(records) - 1):
            row = records[i]
            actual = records[i+1]
            actual_nums = [actual['bai'], actual['shi'], actual['ge']]
            
            # 真实的 和值 与 和尾
            actual_sum = sum(actual_nums)
            actual_tail = actual_sum % 10
            
            row_result = {
                '期号': actual['issue'], 
                '实开奖号': f"{actual['bai']}{actual['shi']}{actual['ge']}",
                '实开和值': actual_sum
            }
            
            for mode in modes:
                mode_key = mode_keys[mode]
                res = run_analysis(records[:i+1], False, mode_key)
                b_c, s_c, g_c, g_pool, tail_preds, sum_preds = res[0], res[1], res[2], res[3], res[4], res[5]
                
                # 1. 核心池全中判定
                hit_pool = all(n in g_pool for n in actual_nums)
                # 2. 和尾命中判定
                hit_tail = actual_tail in tail_preds
                # 3. 和值命中判定
                hit_sum = actual_sum in sum_preds
                
                if actual['bai'] in b_c: results[mode]['bai'] += 1
                if actual['shi'] in s_c: results[mode]['shi'] += 1
                if actual['ge'] in g_c: results[mode]['ge'] += 1
                
                if hit_pool: results[mode]['pool'] += 1
                if hit_tail: results[mode]['tail'] += 1
                if hit_sum: results[mode]['sum'] += 1
                results[mode]['total'] += 1
                
                # 记录具体明细
                row_result[f'{mode}-池'] = "✅" if hit_pool else "❌"
                row_result[f'{mode}-尾'] = "✅" if hit_tail else "❌"
                row_result[f'{mode}-值'] = "✅" if hit_sum else "❌"
                
                current_step += 1
                progress_bar.progress(min(current_step / total_steps, 1.0))
            
            details_for_table.append(row_result)

        st.success(f"近 {n_periods} 期多维回测完成！")
        
        # ==================== 生成汇总对比表 ====================
        summary_data = []
        for mode in modes:
            r = results[mode]
            pool_rate = (r['pool'] / r['total']) * 100
            tail_rate = (r['tail'] / r['total']) * 100
            sum_rate = (r['sum'] / r['total']) * 100
            summary_data.append({
                "分析模式": mode,
                "核心池圈中": f"{r['pool']}次 ({pool_rate:.0f}%)",
                "和尾命中": f"{r['tail']}次 ({tail_rate:.0f}%)",
                "和值命中": f"{r['sum']}次 ({sum_rate:.0f}%)"
            })
        
        st.markdown("### 📊 模式命中率综合对比")
        st.dataframe(pd.DataFrame(summary_data), use_container_width=True)
        
        # ==================== 智能推荐逻辑 ====================
        best_mode = max(modes, key=lambda m: (results[m]['pool'], results[m]['sum'], results[m]['tail']))
        best_pool_rate = (results[best_mode]['pool'] / results[best_mode]['total']) * 100
        best_sum_rate = (results[best_mode]['sum'] / results[best_mode]['total']) * 100
        
        st.error(f"💡 **AI 建议：** 根据近 {n_periods} 期数据，【{best_mode}】模式表现最好！核心池圈中率 {best_pool_rate:.0f}%，和值命中率 {best_sum_rate:.0f}%。今天实战请优先选择该模式！")

        # ==================== 详细每一期明细 ====================
        with st.expander("点击查看每一期的详细对错记录 (✅代表命中)"):
            st.dataframe(pd.DataFrame(details_for_table), use_container_width=True)

with tab3:
    st.subheader("📚 历史预测复盘")
    if not st.session_state['history_records']:
        st.info("复盘库还是空的，请在“本期预测”页计算后，点击“💾 保存本期预测结果到复盘库”。")
    else:
        df_history = pd.DataFrame(st.session_state['history_records'])
        st.dataframe(df_history, use_container_width=True)
        
        csv = df_history.to_csv(index=False).encode('utf-8-sig')
        col_d1, col_d2 = st.columns([1, 1])
        with col_d1:
            st.download_button("📥 下载复盘记录为 Excel/CSV", data=csv, file_name='3d_history_review.csv', mime='text/csv', use_container_width=True)
        with col_d2:
            if st.button("🗑️ 清空复盘库", use_container_width=True):
                st.session_state['history_records'] = []
                st.rerun()
