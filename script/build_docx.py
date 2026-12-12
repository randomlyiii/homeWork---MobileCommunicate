# -*- coding: utf-8 -*-
"""build_docx.py — 生成《移动通信》期末作业初版 docx（含封面占位页）
内容依据：方案.md（冻结版）。公式以文本形式呈现，定稿可在 Word 中替换为公式编辑器。
"""
import os
import io
import re
import zipfile
import tempfile
import pypandoc
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement, parse_xml

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(BASE, 'figures')
OUTDIR = os.path.join(BASE, 'docs')
os.makedirs(OUTDIR, exist_ok=True)
OUT = os.environ.get('DOCX_OUT', os.path.join(OUTDIR, '移动通信期末作业-初版.docx'))

CENTER = WD_ALIGN_PARAGRAPH.CENTER

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.left_margin = sec.right_margin = Cm(2.5)

st = doc.styles['Normal']
st.font.name = 'Times New Roman'
st.font.size = Pt(12)
st.element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'), '宋体')

for hname in ('Heading 1', 'Heading 2'):
    hs = doc.styles[hname]
    hs.font.name = 'Times New Roman'
    hs.element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'), '黑体')
    hs.font.color.rgb = RGBColor(0, 0, 0)


def body(text, indent=True):
    p = doc.add_paragraph()
    r = p.add_run(text)
    p.paragraph_format.line_spacing = 1.4
    if indent:
        p.paragraph_format.first_line_indent = Cm(0.85)
    return p


FORMULA_N = [0]
NS_DECL = ('xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" '
           'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"')
OMML_CACHE = {}


def latex_to_omml(latex, display):
    """LaTeX → OMML 片段（Word/WPS 原生公式对象）。display=True 取 m:oMath 内层以配合制表位编号。"""
    key = (latex, display)
    if key not in OMML_CACHE:
        tex = ('\\[' + latex + '\\]') if display else ('$' + latex + '$')
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, 'm.docx')
            pypandoc.convert_text(tex, 'docx', format='latex', outputfile=out)
            with open(out, 'rb') as f:
                blob = f.read()
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            xml = z.read('word/document.xml').decode('utf-8')
        m = re.search(r'<m:oMath>.*?</m:oMath>', xml, re.S)
        if not m:
            raise ValueError('OMML conversion failed: ' + latex)
        frag = m.group(0)
        if 'xmlns:m=' not in frag.split('>', 1)[0]:
            frag = frag.replace('<m:oMath>', '<m:oMath ' + NS_DECL + '>', 1)
        OMML_CACHE[key] = frag
    return OMML_CACHE[key]


def formula(latex):
    """编号显示公式：居中 + 右侧编号 (n)，公式为 OMML 原生对象。"""
    FORMULA_N[0] += 1
    p = doc.add_paragraph()
    ts = p.paragraph_format.tab_stops
    ts.add_tab_stop(Cm(8.0), WD_TAB_ALIGNMENT.CENTER)
    ts.add_tab_stop(Cm(16.0), WD_TAB_ALIGNMENT.RIGHT)
    p.add_run('\t')
    p._p.append(parse_xml(latex_to_omml(latex, True)))
    p.add_run('\t(%d)' % FORMULA_N[0])
    return p


def body2(segments, indent=True):
    """正文段：str 为普通文本，('m', latex) 为行内 OMML 公式。"""
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.4
    if indent:
        p.paragraph_format.first_line_indent = Cm(0.85)
    for seg in segments:
        if isinstance(seg, tuple):
            p._p.append(parse_xml(latex_to_omml(seg[1], False)))
        else:
            p.add_run(seg)
    return p


def tcap(text):
    p = doc.add_paragraph()
    p.alignment = CENTER
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(10.5)
    return p


def add_page_number(document):
    p = document.sections[0].footer.paragraphs[0]
    p.alignment = CENTER
    fld = OxmlElement('w:fldSimple')
    fld.set(qn('w:instr'), 'PAGE')
    r = OxmlElement('w:r')
    t = OxmlElement('w:t')
    t.text = '1'
    r.append(t)
    fld.append(r)
    p._p.append(fld)


def fig(name, cap, width=14.0):
    p = doc.add_paragraph()
    p.alignment = CENTER
    p.add_run().add_picture(os.path.join(FIG, name), width=Cm(width))
    c = doc.add_paragraph()
    c.alignment = CENTER
    r = c.add_run(cap)
    r.bold = True
    r.font.size = Pt(10.5)


def table(rows):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = 'Table Grid'
    t.alignment = CENTER
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = t.cell(i, j)
            cell.text = ''
            r = cell.paragraphs[0].add_run(str(val))
            r.font.size = Pt(10.5)
            if i == 0:
                r.bold = True
    return t


# ============ 封面占位页（用户自填） ============
for _ in range(3):
    doc.add_paragraph()
p = doc.add_paragraph(); p.alignment = CENTER
r = p.add_run('《移动通信》期末作业'); r.bold = True; r.font.size = Pt(26)
doc.add_paragraph()
p = doc.add_paragraph(); p.alignment = CENTER
r = p.add_run('低空网络中无人机对地通信系统的信道建模与性能仿真'); r.bold = True; r.font.size = Pt(15)
for _ in range(4):
    doc.add_paragraph()
for label in ['课 程 名 称：移动通信',
              '班　　　级：＿＿＿＿＿＿＿＿＿＿＿＿',
              '姓　　　名：＿＿＿＿＿＿＿＿＿＿＿＿',
              '学　　　号：＿＿＿＿＿＿＿＿＿＿＿＿',
              '指 导 教 师：＿＿＿＿＿＿＿＿＿＿＿＿',
              '提 交 日 期：＿＿＿＿年＿＿月＿＿日']:
    p = doc.add_paragraph(); p.alignment = CENTER
    r = p.add_run(label); r.font.size = Pt(14)
doc.add_page_break()

# ============ 摘要与关键词 ============
doc.add_heading('摘要', level=1)
body('针对低空网络中无人机对地通信的可靠性问题，本文建立了空地（A2G）两状态信道模型：LoS 概率采用 Al-Hourani 仰角经验模型，路径损耗采用含环境附加损耗的自由空间模型，小尺度衰落分别以 Rician 与 Rayleigh 描述，并推导了两状态混合的中断概率闭式表达。基于 MATLAB 的仿真表明：中断概率随发射信噪比增大而下降，且存在由 NLoS 概率决定的中断平台；密集城区的中断概率约为城区的两倍；平均容量随发射信噪比单调增长，并随无人机高度呈先增后减特性，存在与覆盖半径对应的最优高度（水平距离 300 m 时约 270 m）。研究结果可为低空通信网络的部署高度与链路预算设计提供参考。')
body('关键词：低空网络；无人机通信；空地信道模型；中断概率；信道容量', indent=False)

# ============ 一、背景 ============
doc.add_heading('一、背景', level=1)
body('低空经济已成为我国战略性新兴产业。2024 年，"低空经济"首次写入《政府工作报告》；工业和信息化部等四部委印发的《通用航空装备创新应用实施方案（2024—2030 年）》[6]提出，到 2030 年推动低空经济形成万亿级市场规模；据赛迪研究院《中国低空经济发展研究报告（2024）》，2023 年我国低空经济规模已达 5059.5 亿元。无人机是低空网络的核心节点，在应急通信、物流配送、电力巡检等场景中需要与地面用户保持可靠的无线连接；3GPP 自 Release 15 起即在 TR 36.777 中研究蜂窝网络对空中载具的增强支持[5]。然而，无人机对地（A2G）链路的传播特性与地面蜂窝信道显著不同：链路以视距（LoS）成分为主，但在低仰角时受建筑物遮挡，会在 LoS 与非视距（NLoS）状态之间随机切换[3][4]，使接收信噪比随无人机高度、水平距离和环境类型明显变化。因此，建立准确的 A2G 信道模型，并定量分析中断概率与信道容量随系统参数的变化规律，对低空通信网络的部署设计具有直接意义。本文针对单无人机对单地面用户的下行场景建立 A2G 信道模型，推导中断概率闭式表达，并利用 MATLAB 仿真研究高度、距离、环境与信噪比门限等参数对通信可靠性与容量的影响。')

# ============ 二、系统模型 ============
doc.add_heading('二、系统模型', level=1)
body('本文考虑单无人机对单地面用户的下行通信系统，如图 1 所示。无人机以高度 H 悬停于距地面用户水平距离 d 处，载频 f₀ = 2 GHz。系统由三部分构成：')
body('（1）空中节点：无人机搭载通信收发设备，发射功率 P_t = 30 dBm，经 A2G 链路向地面用户发送信号；其三维位置由高度 H 与地面投影点共同确定，是链路的可控参数。', indent=False)
body('（2）地面用户：单天线接收机，位于建筑群中，接收信号质量由瞬时信噪比 γ 决定，当 γ 低于门限 γ_th 时通信中断。', indent=False)
body('（3）信道环境：城市环境下链路可能被建筑物遮挡。遮挡与否由仰角 θ 决定：无遮挡时链路处于 LoS 状态，衰落较轻；被遮挡时处于 NLoS 状态，附加较大穿透损耗。', indent=False)
fig('fig1.png', '图1  UAV 对地通信系统几何模型')
formula(r'l=\sqrt{H^{2}+d^{2}},\quad \theta=\arctan(H/d)')
body('图 1 中各几何参数的关系如式（1）所示：斜距 l 决定路径损耗，仰角 θ 决定 LoS/NLoS 状态概率。实线为 LoS 链路，虚线表示信号经建筑物反射/绕射到达用户的 NLoS 路径。高度 H 与水平距离 d 通过 l 与 θ 共同决定链路的大尺度衰落特性，是本文仿真的两个核心可变参数。图中各元素与系统构成的对应关系为：无人机对应空中节点（1），地面用户对应接收端（2），建筑物代表信道环境中的遮挡物（3），地面投影点用于标定 H 与 d 的几何关系。')

# ============ 三、信道模型 ============
doc.add_heading('三、A2G 信道模型', level=1)
doc.add_heading('3.1  LoS 概率模型', level=2)
body('城市环境中链路处于 LoS 状态的概率随仰角增大而增大，采用 Al-Hourani 等基于 ITU-R 建筑高度统计提出的经验模型[2]，即式（2）：')
formula(r'P_{\mathrm{LoS}}(\theta)=\dfrac{1}{1+a\,e^{-b(\theta-a)}},\quad P_{\mathrm{NLoS}}=1-P_{\mathrm{LoS}}')
body('其中 θ 为地面用户处的仰角（单位：度），a、b 为环境相关参数，取值见表 1。')
tcap('表 1  环境参数（Al-Hourani, GLOBECOM 2014）')
table([['环境', 'a', 'b', 'η_LoS (dB)', 'η_NLoS (dB)'],
       ['郊区', '4.88', '0.43', '0.1', '21'],
       ['城区', '9.61', '0.16', '1.0', '20'],
       ['密集城区', '12.08', '0.11', '1.6', '23']])
doc.add_paragraph()
doc.add_heading('3.2  路径损耗模型', level=2)
body('LoS 与 NLoS 状态下的路径损耗（dB）分别如式（3）、式（4）所示：')
formula(r'L_{\mathrm{LoS}}=20\log_{10} l+20\log_{10} f_{0}+20\log_{10}\!\left(\frac{4\pi}{c}\right)+\eta_{\mathrm{LoS}}')
formula(r'L_{\mathrm{NLoS}}=20\log_{10} l+20\log_{10} f_{0}+20\log_{10}\!\left(\frac{4\pi}{c}\right)+\eta_{\mathrm{NLoS}}')
body('其中 l 为收发三维斜距（m），f₀ 为载频（Hz），c 为光速，η_LoS/η_NLoS 为环境附加损耗（dB），见表 1。NLoS 状态的附加损耗远大于 LoS 状态，是城市环境中链路质量恶化的主要来源[2]。')
doc.add_heading('3.3  接收信噪比与衰落模型', level=2)
body('两种状态按概率混合后的平均接收功率增益（线性域）如式（5）所示：')
formula(r'g=P_{\mathrm{LoS}}\,10^{-L_{\mathrm{LoS}}/10}+P_{\mathrm{NLoS}}\,10^{-L_{\mathrm{NLoS}}/10}')
body('其中 P_LoS、P_NLoS 由式（2）给出；g 用于表征平均信道增益，后文式（8）、式（10）按 LoS/NLoS 状态分别计算。')
body('该信道下接收信号的输入—输出关系如式（6）所示：')
formula(r'y=\sqrt{P_{t}/L}\;h\,x+n')
body('其中 x 为发送符号（E|x|² = 1），y 为接收信号，n 为复高斯噪声（方差 N₀B），h 为小尺度衰落系数；式（6）（7）中的 L 为含路径损耗的线性功率衰减因子（即式（3）（4）损耗经 10^(L_dB/10) 换算的线性值，LoS/NLoS 状态取值不同）。由此得接收信噪比如式（7）所示：')
formula(r'\gamma=\frac{P_{t}\,|h|^{2}}{L\,N_{0}\,B}')
body('LoS 状态下 h 服从 Rician 衰落（K = 10 dB，惯用取值），NLoS 状态下 h 服从 Rayleigh 衰落，二者均值均归一为 1。')
doc.add_heading('3.4  中断概率', level=2)
body2(['中断概率定义为接收信噪比低于门限的概率，即作业要求的基本形式 ', ('m', r'P_{out}=\Pr(r<r_{th})'), '。当 ', ('m', r'r_{th}'), ' 以速率门限 ', ('m', r'R_{th}'), ' 给出时，由香农公式可得等价关系 ', ('m', r'C<R_{th}\Longleftrightarrow\gamma<2^{R_{th}}-1'), '，即 ', ('m', r'P_{out}=F_{\gamma}\!\left(2^{R_{th}}-1\right)'), '，', ('m', r'F_{\gamma}(\cdot)'), ' 为 ', ('m', r'\gamma'), ' 的累积分布函数。两状态混合下的闭式表达如式（8）所示：'])
formula(r'P_{out}(\gamma_{th})=P_{\mathrm{LoS}}\!\left[1-Q_{1}\!\left(\sqrt{2K},\sqrt{\frac{2(K+1)\gamma_{th}}{\bar{\gamma}_{\mathrm{LoS}}}}\right)\right]+P_{\mathrm{NLoS}}\!\left[1-e^{-\gamma_{th}/\bar{\gamma}_{\mathrm{NLoS}}}\right]')
body('其中 γ̄_LoS、γ̄_NLoS 分别为两状态下的平均接收信噪比，Q₁(·,·) 为一阶 Marcum Q 函数，K 为 Rician K 因子。')
doc.add_heading('3.5  信道容量', level=2)
body('由香农公式，瞬时信道容量（频谱效率）如式（9）所示；对衰落与 LoS/NLoS 状态随机性取期望，得平均容量如式（10）所示：')
formula(r'C=\log_{2}(1+\gamma)\;\;\mathrm{bit/s/Hz}')
formula(r'\bar{C}=\mathrm{E}\!\left[\log_{2}(1+\gamma)\right]')
body('本文采用蒙特卡洛方法（每点 1×10⁵ 次随机实现）数值计算平均容量。')

# ============ 四、仿真设置与结果分析 ============
doc.add_heading('四、仿真设置与结果分析', level=1)
body('仿真基于 MATLAB R2024b，主要参数见表 2；图 3、图 6 中 ρ 在 90–140 dB 范围内扫描，物理上等价于改变发射功率（ρ = 134 dB 对应 P_t = 30 dBm）。')
tcap('表 2  仿真参数')
table([['参数', '符号', '取值'],
       ['载频', 'f₀', '2 GHz'],
       ['发射功率', 'P_t', '30 dBm'],
       ['系统带宽', 'B', '10 MHz'],
       ['噪声功率谱密度', 'N₀', '−174 dBm/Hz'],
       ['发射信噪比', 'ρ = P_t/(N₀B)', '134 dB'],
       ['Rician K 因子', 'K', '10 dB'],
       ['蒙特卡洛样本数', '—', '1×10⁵（rng(2026)）'],
       ['仿真环境', '—', '城区（部分图对比密集城区/郊区）']])
doc.add_paragraph()

fig('fig2.png', '图2  LoS 概率随仰角的变化（Al-Hourani 模型）')
body('分析：三种环境下的 LoS 概率均随仰角 θ 单调增大——仰角越大，链路与建筑物顶部夹角越大，被遮挡概率越小。郊区曲线上升最快（θ ≈ 15° 时即接近 1），密集城区最慢（θ = 60° 时约 0.94，θ > 80° 后才接近 1），原因是密集城区建筑更高更密，参数 a、b 对应更大的遮挡概率。该结果说明低空飞行段（小仰角）链路大概率处于 NLoS 状态，链路预算必须按 NLoS 情况设计；同时提高无人机高度是增大 LoS 占比的直接手段。')

fig('fig3.png', '图3  中断概率随发射信噪比的变化（城区，d = 500 m）')
body('分析：中断概率随发射信噪比 ρ 增大而显著下降；低 ρ 区域曲线趋于平坦，中断平台约为 1 − P_LoS ≈ 0.88（H = 100 m 曲线；H = 50 m 平台约 0.95，H = 200 m 约 0.58），由 NLoS 支路（占比约 88%）的深衰落决定，说明单纯提高发射功率无法突破由遮挡概率决定的可靠性上限。同一 ρ 下 H = 200 m 的中断概率最低，因为仰角增大使 P_LoS 由 0.05 升至约 0.45。图中蒙特卡洛统计点（1×10⁵ 样本，统计涨落约 ±0.3%）与解析曲线完全吻合，验证了信道模型与闭式表达的正确性。对部署的含义是：在功率受限时，调整高度是改善可靠性的有效途径。')

fig('fig4.png', '图4  中断概率随水平距离的变化（H = 100 m，ρ = 134 dB）')
body('分析：中断概率随水平距离 d 增大而持续上升，原因是斜距 l 增大使路径损耗增加、平均信噪比下降。同一距离下密集城区的中断概率显著高于城区——d = 1000 m 时分别约为 0.053 与 0.026，相差约一倍，因为密集城区的 LoS 概率更低且 η_NLoS 更大（23 dB 对 20 dB）。这说明环境越复杂，可服务半径越小；对城区边缘用户需提高发射功率或引入中继/多无人机协同。')

fig('fig5.png', '图5  中断概率随信噪比门限的变化（H = 100 m，d = 500 m）')
body('分析：中断概率随门限 γ_th 增大而增大，且半对数坐标下近似线性——由于中断主要由 NLoS 支路的 Rayleigh 衰落尾部决定，其 CDF 在小门限区近似指数形式，门限每提高 10 dB，中断概率约增大一个数量级。密集城区曲线整体高于城区，与图 4 规律一致。该结果意味着采用高阶调制（对应高 γ_th）会显著牺牲链路可靠性，实际系统应在频谱效率与中断概率之间折中，采用自适应调制编码。')

fig('fig6.png', '图6  平均容量随发射信噪比的变化（城区，d = 500 m）')
body('分析：平均容量随发射信噪比单调增大，符合香农公式的对数增长规律；ρ = 140 dB 时 H = 200 m 的平均容量约 11 bit/s/Hz，明显高于 H = 50 m 与 H = 100 m，与图 3 中"高度提高 LoS 占比从而改善信噪比"的机制一致。曲线在高 ρ 区仍保持上升趋势但斜率逐渐减小，表明功率提升带来的容量增益呈边际递减。提高无人机高度对可靠性与容量具有双重增益，且不消耗额外功率。')

fig('fig7.png', '图7  平均容量随无人机高度的变化（城区，ρ = 134 dB）')
body('分析：d = 300 m 时平均容量随高度先增后减，在 H ≈ 270 m 处取得峰值约 13.6 bit/s/Hz，呈现明显的"最优高度"现象——高度升高一方面增大仰角从而提高 LoS 概率，另一方面增大传播距离从而加大路径损耗，两者作用相抵时容量最大；继续升高则距离损耗占主导，容量回落。d = 600 m 时曲线在 500 m 范围内仍上升，说明最优高度随服务半径增大而增大（约为覆盖半径同量级）。该现象与 Al-Hourani 等关于最优 LAP 高度的经典结论一致[1]，对部署的指导是：应按目标覆盖半径选择飞行高度，而非越高越好。')

# ============ 五、结论 ============
doc.add_heading('五、结论', level=1)
body('本文建立了低空网络中无人机对地通信的 A2G 信道模型：链路分为 LoS/NLoS 两状态，LoS 概率由 Al-Hourani 仰角经验模型刻画，路径损耗采用含环境附加损耗的自由空间模型，小尺度衰落分别用 Rician 与 Rayleigh 描述，并推导了两状态混合的中断概率闭式表达。仿真结果表明：中断概率随发射信噪比增大而下降，且存在由 NLoS 概率决定的中断平台；密集城区中断概率约为城区的两倍，水平距离增大使可靠性持续恶化；平均容量随信噪比单调增长；容量随无人机高度呈先增后减特性，存在与覆盖半径对应的最优高度（d = 300 m 时约 270 m）。上述结论可为低空通信网络的无人机部署高度选择与链路预算设计提供参考。受篇幅所限，本文采用单无人机对单用户、悬停静止的两状态信道模型，未考虑无人机机动引入的多普勒效应与时变信道；后续工作可扩展至动态场景与多用户干扰下的性能分析。')

# ============ 参考文献 ============
doc.add_heading('参考文献', level=1)
refs = [
    'A. Al-Hourani, S. Kandeepan, S. Lardner, "Optimal LAP altitude for maximum coverage," IEEE Wireless Communications Letters, vol. 3, no. 6, pp. 569–572, Dec. 2014.',
    'A. Al-Hourani, S. Kandeepan, A. Jamalipour, "Modeling air-to-ground path loss for low altitude platforms in urban environments," in Proc. IEEE GLOBECOM, Austin, TX, USA, 2014.',
    'A. A. Khuwaja, Y. Chen, N. Zhao, M.-S. Alouini, P. Dobbins, "A survey of channel modeling for UAV communications," IEEE Communications Surveys & Tutorials, vol. 20, no. 4, pp. 2804–2821, 2018.',
    'M. Mozaffari, W. Saad, M. Bennis, Y.-H. Nam, M. Debbah, "A tutorial on UAVs for wireless networks: Applications, challenges, and open problems," IEEE Communications Surveys & Tutorials, vol. 21, no. 3, pp. 2334–2360, 2019.',
    '3GPP TR 36.777 V15.0.0, "Enhanced LTE support for aerial vehicles," 3GPP, 2018-01.',
    '工业和信息化部、科学技术部、财政部、中国民用航空局，《通用航空装备创新应用实施方案（2024—2030 年）》，2024 年 3 月.',
]
for i, r in enumerate(refs, 1):
    p = doc.add_paragraph()
    p.add_run('[%d] ' % i + r).font.size = Pt(10.5)

add_page_number(doc)
doc.save(OUT)
print('DOCX-SAVED:', OUT)
