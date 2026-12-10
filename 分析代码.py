# 网络访问日志分析：数据读取、统计、异常筛选与可视化
import csv
import argparse
import io
from contextlib import redirect_stdout
from pathlib import Path
from collections import Counter
from datetime import datetime, timedelta
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.ticker import MaxNLocator

# ==================== 队友第一部分：模拟数据和时间解析 ====================
# mnsj 是队友提供的 12 条模拟数据；默认程序读取教师提供的 CSV。
mnsj = [
    # —— 09:00～09:03 之间，192.0.2.10 连续 6 次访问 /index（中间夹 1 条 .20 的正常访问）——
    # 6 次访问集中在 3 分钟内，是后面“短时间内重复访问（如 5 分钟内同一 IP ≥ N 次）”
    # 规则要重点标记的可疑对象，也是 IP 排行榜第一名的来源。
    {"访问时间": "2026-12-01 09:00:00", "IP地址": "192.0.2.10", "访问页面": "/index", "状态码": 200},
    {"访问时间": "2026-12-01 09:00:20", "IP地址": "192.0.2.10", "访问页面": "/index", "状态码": 200},
    {"访问时间": "2026-12-01 09:00:45", "IP地址": "192.0.2.20", "访问页面": "/news", "状态码": 200},
    {"访问时间": "2026-12-01 09:01:00", "IP地址": "192.0.2.10", "访问页面": "/index", "状态码": 200},
    {"访问时间": "2026-12-01 09:01:30", "IP地址": "192.0.2.10", "访问页面": "/index", "状态码": 200},
    {"访问时间": "2026-12-01 09:02:00", "IP地址": "192.0.2.10", "访问页面": "/index", "状态码": 200},
    {"访问时间": "2026-12-01 09:03:00", "IP地址": "192.0.2.10", "访问页面": "/index", "状态码": 200},
    # —— 以下是一条 404：192.0.2.30 访问了不存在的页面 /old-page ——
    # 用于演示“按状态码统计”时 404 的出现，也属于需要关注的异常访问。
    {"访问时间": "2026-12-01 09:12:05", "IP地址": "192.0.2.30", "访问页面": "/old-page", "状态码": 404},
    # —— 10 点之后的 4 条分散访问：不同 IP、不同页面 ——
    {"访问时间": "2026-12-01 10:03:14", "IP地址": "192.0.2.20", "访问页面": "/search", "状态码": 200},
    # 这一条是 500：服务器内部错误，与 404 一起构成“异常状态码”样本。
    {"访问时间": "2026-12-01 10:14:23", "IP地址": "192.0.2.40", "访问页面": "/search", "状态码": 500},
    {"访问时间": "2026-12-01 10:25:00", "IP地址": "192.0.2.30", "访问页面": "/news", "状态码": 200},
    {"访问时间": "2026-12-01 11:05:00", "IP地址": "192.0.2.40", "访问页面": "/index", "状态码": 200},
]


def wzp(rzjl):
    """参照队友的代码，复制记录并把时间字符串转为 datetime。"""
    jxjg = []
    for jl in rzjl:
        jxjl = jl.copy()
        jxjl["访问时间"] = datetime.strptime(
            jl["访问时间"], "%Y-%m-%d %H:%M:%S"
        )
        jxjg.append(jxjl)
    return jxjg


# ==================== 队友第二部分：异常记录筛选 ====================
def wzz(rzjl, ckfz=5, zscs=3):
    """逐条回看同一 IP 的记录，保留队友的窗口和状态码判断口径。"""
    if ckfz <= 0 or zscs < 2:
        raise ValueError("窗口必须大于 0，次数阈值必须至少为 2")
    ck = timedelta(minutes=ckfz)
    bjrz = []
    for jl in rzjl:
        csj = 0
        for qtjl in rzjl:
            sjc = jl["访问时间"] - qtjl["访问时间"]
            # 包含窗口两端，同一时刻的记录也全部计入。
            if (qtjl["IP地址"] == jl["IP地址"]
                    and timedelta(0) <= sjc <= ck):
                csj += 1
        bjlx = []
        if csj >= zscs:
            bjlx.append("高频访问")
        if int(jl["状态码"]) >= 400:
            bjlx.append("异常状态码")
        xjl = jl.copy()
        xjl["是否可疑"] = len(bjlx) > 0
        xjl["可疑类型"] = " + ".join(bjlx)
        xjl["窗口内次数"] = csj
        bjrz.append(xjl)
    return bjrz


def wzy(rzjl, wjlj):
    """把带标记的日志导出为 Excel 可打开的 UTF-8 CSV。"""
    if not rzjl:
        return
    with open(wjlj, "w", encoding="utf-8-sig", newline="") as wj:
        xz = csv.DictWriter(wj, fieldnames=list(rzjl[0].keys()))
        xz.writeheader()
        for jl in rzjl:
            yh = jl.copy()
            yh["访问时间"] = yh["访问时间"].strftime("%Y-%m-%d %H:%M:%S")
            xz.writerow(yh)


# ==================== 数据读取、统计与可视化 ====================
jcml = Path(__file__).resolve().parent

def zjy(wjlj):
    """读取并检查 CSV，发现错误时指出行号，避免错误数据进入统计。"""
    bxzd = ('访问时间', 'IP地址', '访问页面', '状态码')
    with open(wjlj, encoding='utf-8-sig', newline='') as wj:
        dq = csv.DictReader(wj)
        if not dq.fieldnames or not all(zd in dq.fieldnames for zd in bxzd):
            raise ValueError('CSV 必须包含：访问时间、IP地址、访问页面、状态码')
        jllb = []
        for hh, yh in enumerate(dq, start=2):
            for zd in bxzd:
                if yh.get(zd) is None or not yh[zd].strip():
                    raise ValueError(f'CSV 第 {hh} 行的「{zd}」为空')
                yh[zd] = yh[zd].strip()
            try:
                datetime.strptime(yh['访问时间'], '%Y-%m-%d %H:%M:%S')
            except ValueError:
                raise ValueError(f'CSV 第 {hh} 行时间格式错误，需为 年-月-日 时:分:秒') from None
            if not yh['状态码'].isdigit() or not 100 <= int(yh['状态码']) <= 599:
                raise ValueError(f'CSV 第 {hh} 行状态码应为 100 到 599 的整数')
            jllb.append(yh)
    if not jllb:
        raise ValueError('CSV 没有数据记录')
    return jllb

def zr(rzjl, zd):
    csd = Counter(yh[zd] for yh in rzjl)
    print('\n' + zd + '统计：')
    for z, csj in csd.most_common():
        print(f'{z}: {csj} 次')
    return csd

def jzh():
    ztmc = {wj.name for wj in font_manager.fontManager.ttflist}
    for mc in ['Microsoft YaHei', 'SimHei', 'PingFang SC', 'Heiti SC', 'Arial Unicode MS', 'Noto Sans CJK SC']:
        if mc in ztmc:
            plt.rcParams['font.sans-serif'] = [mc]
            break
    plt.rcParams['axes.unicode_minus'] = False

def wjq(rzjl, scml):
    """统计真实日志并绘图：颜色说明类别，数值均由数据计算。"""
    jzh()
    iptj = Counter()
    xstj = Counter()
    for jl in rzjl:
        iptj[jl['IP地址']] += 1
        xs = jl['访问时间'].replace(minute=0, second=0, microsecond=0)
        xstj[xs] += 1

    # 图一：同一最高值使用同一种颜色，避免把并列解释成不同等级。
    ipph = iptj.most_common(10)
    ipdz = [xm[0] for xm in ipph]
    csd = [xm[1] for xm in ipph]
    zdcs = max(csd)
    pjs = len(rzjl) / len(iptj)
    ys = ['#E27C55' if csj == zdcs else '#479A9A' for csj in csd]
    tb, zt = plt.subplots(figsize=(11, 6.3), facecolor='#EAF1F1')
    zt.set_facecolor('#F8FAF6')
    zx = zt.bar(ipdz, csd, color=ys, width=0.65, edgecolor='white', linewidth=1.2, zorder=3)
    for z, csj in zip(zx, csd):
        zt.text(z.get_x() + z.get_width() / 2, csj + 0.35,
                f'{csj} 次\n{csj / len(rzjl):.1%}', ha='center', va='bottom', fontsize=10,
                bbox=dict(facecolor='#F8FAF6', edgecolor='none', pad=1.3), zorder=5)
    zt.axhline(pjs, color='#765B9B', linestyle='--', linewidth=1.6,
               label=f'每个 IP 平均 {pjs:.1f} 次', zorder=2)
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    tl = [Patch(facecolor='#E27C55', label='访问次数并列最高'),
          Patch(facecolor='#479A9A', label='其他 IP'),
          Line2D([0], [0], color='#765B9B', linestyle='--', label=f'每个 IP 平均 {pjs:.1f} 次')]
    zt.legend(handles=tl, loc='upper right', frameon=True, ncol=3, fontsize=9)
    zt.set_title('网络访问来源：IP 访问次数对比', fontsize=16, fontweight='bold', pad=18)
    zt.set_xlabel('IP 地址', labelpad=10)
    zt.set_ylabel('访问次数（次）')
    zt.yaxis.set_major_locator(MaxNLocator(integer=True))
    zt.set_ylim(0, zdcs * 1.35 + 1)
    zt.tick_params(axis='x', rotation=25)
    zt.grid(axis='y', color='#D8E4E1', linewidth=0.8, zorder=0)
    zt.spines['top'].set_visible(False)
    zt.spines['right'].set_visible(False)
    tb.text(0.5, 0.012, f'统计范围：{len(rzjl)} 条模拟访问记录  |  共 {len(iptj)} 个 IP  |  柱上百分比为占全部记录的比例',
            ha='center', fontsize=9, color='#526360')
    tb.tight_layout(rect=(0, 0.045, 1, 1))
    tb.savefig(scml / 'Top_IP访问次数.png', dpi=300, facecolor=tb.get_facecolor())
    plt.close(tb)

    # 图二：按真实日期和小时分组，补齐中间没有访问的小时。
    dqsj = min(xstj)
    jssj = max(xstj)
    xslb = []
    while dqsj <= jssj:
        xslb.append(dqsj)
        dqsj += timedelta(hours=1)
    csd = [xstj[xs] for xs in xslb]
    pjs = sum(csd) / len(csd)
    zgcs = max(csd)
    tb, zt = plt.subplots(figsize=(11, 6.3), facecolor='#F3EEE6')
    zt.set_facecolor('#FFFCF7')
    zt.plot(xslb, csd, color='#357B9C', linewidth=2.4, marker='o', markersize=6,
            markerfacecolor='#FFFFFF', markeredgewidth=1.7, label='每小时访问量', zorder=3)
    zt.fill_between(xslb, csd, color='#9FC9CF', alpha=0.32, zorder=1)
    zt.axhline(pjs, color='#9B79AD', linestyle='--', linewidth=1.5,
               label=f'小时平均 {pjs:.1f} 次', zorder=2)
    for xs, csj in zip(xslb, csd):
        zt.annotate(str(csj), (xs, csj), xytext=(0, 8), textcoords='offset points',
                    ha='center', fontsize=9, color='#315366')
        if csj == zgcs:
            zt.scatter(xs, csj, s=90, color='#E27C55', edgecolor='white', linewidth=1, zorder=4)
    zt.scatter([], [], s=65, color='#E27C55', label=f'最高值 {zgcs} 次')
    zt.legend(loc='upper left', ncol=3, fontsize=9, frameon=True)
    zt.set_title('网站访问节奏：每小时访问量', fontsize=16, fontweight='bold', pad=18)
    zt.set_xlabel('日期与小时', labelpad=10)
    zt.set_ylabel('访问次数（次）')
    zt.set_ylim(0, zgcs * 1.35 + 1)
    zt.yaxis.set_major_locator(MaxNLocator(integer=True))
    zt.grid(axis='y', color='#E8E0D3', linewidth=0.8)
    zt.spines['top'].set_visible(False)
    zt.spines['right'].set_visible(False)
    tb.autofmt_xdate(rotation=25)
    tb.text(0.5, 0.012, f'统计范围：{len(rzjl)} 条模拟访问记录  |  共 {len(xslb)} 个小时  |  首尾小时可能不完整',
            ha='center', fontsize=9, color='#6C6257')
    tb.tight_layout(rect=(0, 0.045, 1, 1))
    tb.savefig(scml / '每小时访问量.png', dpi=300, facecolor=tb.get_facecolor())
    plt.close(tb)
    with open(scml / '每小时访问量.csv', 'w', encoding='utf-8-sig', newline='') as wj:
        xz = csv.writer(wj)
        xz.writerow(['日期与小时', '访问次数'])
        for xs in xslb:
            xz.writerow([xs.strftime('%Y-%m-%d %H:00:00'), xstj[xs]])
    return xstj

def tjbg(rzjl, bjrz, sjly, ck, yz):
    """输出统计结果；两种规则可同时命中，合计时要去重。"""
    print('数据来源：', sjly)
    print('记录总数：', len(rzjl))
    print('时间范围：', min(jlx['访问时间'] for jlx in rzjl), '至', max(jlx['访问时间'] for jlx in rzjl))
    for zd in ('IP地址', '访问页面', '状态码'):
        zr(rzjl, zd)

    gpjl = [jlx for jlx in bjrz if '高频访问' in jlx['可疑类型']]
    ztmyc = [jlx for jlx in bjrz if '异常状态码' in jlx['可疑类型']]
    cfdj = [jlx for jlx in gpjl if '异常状态码' in jlx['可疑类型']]
    bjlb = [jlx for jlx in bjrz if jlx['是否可疑']]
    print(f'\n筛选规则：回看 {ck} 分钟，同一 IP 至少 {yz} 次；或状态码 >= 400')
    print(f'高频记录 {len(gpjl)} 条，状态码异常 {len(ztmyc)} 条，两类同时命中 {len(cfdj)} 条')
    print(f'去重后共标记 {len(bjlb)} 条（{len(gpjl)} + {len(ztmyc)} - {len(cfdj)}）')
    print('\n各 IP 的窗口内最高次数：')
    zgcs = {}
    for yh in bjrz:
        ipdz = yh['IP地址']
        zgcs[ipdz] = max(zgcs.get(ipdz, 0), yh['窗口内次数'])
    for ipdz, csj in sorted(zgcs.items(), key=lambda item: (-item[1], item[0])):
        print(f'{ipdz}: {csj} 次')
    print('\n标记记录（时间 / IP / 页面 / 状态码 / 窗口内次数 / 命中类型）：')
    if not bjlb:
        print('无')
    for yh in bjlb:
        print(f"{yh['访问时间']}  {yh['IP地址']}  {yh['访问页面']}  "
              f"{yh['状态码']}  {yh['窗口内次数']}  {yh['可疑类型']}")
    print('\n提示：记录标记是待复核线索；IP 不等于个人，高频不等于违法。')
    print('404、403 等是响应状态；500 通常是服务端错误，不能单独推断访问者行为。')
    print('阈值仅用于教学演示，应结合实际数据和业务情况调整。')

def zcx():
    csql = argparse.ArgumentParser(description='网络访问日志分析')
    csql.add_argument('--sample', action='store_true', help='使用队友的12条模拟样例')
    csql.add_argument('--csv', help='输入 CSV 路径；默认使用教师数据')
    csql.add_argument('--window', type=int, default=5, help='回看窗口分钟数，默认5')
    csql.add_argument('--threshold', type=int, default=3, help='高频次数阈值，默认3')
    cs = csql.parse_args()
    if cs.sample and cs.csv:
        csql.error('--sample 和 --csv 不能同时使用')
    if cs.window <= 0 or cs.threshold < 2:
        csql.error('窗口必须大于 0，次数阈值必须至少为 2')
    csvlj = Path(cs.csv) if cs.csv else jcml / '01_模拟网络访问日志.csv'
    try:
        ysjl = mnsj if cs.sample else zjy(csvlj)
    except (OSError, UnicodeError, ValueError) as cw:
        csql.exit(2, f'数据读取失败：{cw}\n')
    rzjl = wzp(ysjl)
    if not rzjl:
        raise ValueError('没有可分析的日志')
    # 自定义输入和参数单独输出，避免覆盖默认分析结果。
    if cs.csv:
        wjm = '结果_其他CSV'
    else:
        wjm = '结果_队友12条样例' if cs.sample else '结果_教师CSV'
    if cs.window != 5 or cs.threshold != 3:
        wjm += f'_窗口{cs.window}分钟_阈值{cs.threshold}次'
    scml = jcml / wjm
    scml.mkdir(exist_ok=True)
    bjrz = wzz(rzjl, ckfz=cs.window, zscs=cs.threshold)
    wzy(bjrz, str(scml / '带标记的访问日志.csv'))
    # 同一份文字既在屏幕展示，也保存为文件，便于交给汇报同学。
    hcq = io.StringIO()
    with redirect_stdout(hcq):
        tjbg(rzjl, bjrz, '队友12条样例' if cs.sample else csvlj.name,
               cs.window, cs.threshold)
    wb = hcq.getvalue()
    print(wb)
    (scml / '统计与筛选结果.txt').write_text(wb, encoding='utf-8-sig')
    xstj = wjq(rzjl, scml)
    print('各小时计数之和：', sum(xstj.values()))
    print('输出目录：', scml)

if __name__ == '__main__':
    zcx()
