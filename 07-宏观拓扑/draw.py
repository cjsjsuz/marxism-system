# -*- coding: utf-8 -*-
"""马列主义宏观拓扑图：手工坐标 + 正交/贝塞尔布线 + 穿框检测 + 渲染
用法：python3 draw.py check   # 只查边是否穿过节点框
      python3 draw.py         # 出图
"""
from PIL import Image, ImageDraw, ImageFont
import math, sys

W, H = 1900, 2960
Y0, ROW = 380, 132
NH, NW = 82, 284
CTR = {0: 340, 1: 672, 2: 1004, 3: 1336, 4: 1668}
FONT = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
f_big  = ImageFont.truetype(FONT, 46)
f_mid  = ImageFont.truetype(FONT, 26)
f_node = ImageFont.truetype(FONT, 22)
f_tiny = ImageFont.truetype(FONT, 19)
f_cap  = ImageFont.truetype(FONT, 21)

INK   = (28, 28, 28)
PAPER = (253, 251, 245)
GREY  = (120, 116, 108)

G = {  # 组: (边色, 填充色)
 "A": ((47, 79, 111),  (231, 238, 245)),
 "B": ((154, 91, 30),  (251, 238, 224)),
 "C": ((140, 43, 40),  (247, 226, 223)),
 "D": ((91, 58, 114),  (238, 226, 242)),
 "E": ((47, 95, 63),   (227, 240, 230)),
 "F": ((31, 95, 90),   (223, 240, 238)),
}
NODES = {
 "N01": ("现实的个人·物质生产", "出发点：《德意志意识形态》", 2, 1, "A"),
 "N02": ("唯物辩证法", "矛盾分析·从抽象上升到具体", 1, 2, "A"),
 "N03": ("生产力", "劳动资料·劳动者·科学", 3, 2, "A"),
 "N04": ("生产关系", "所有·地位·分配", 2, 3, "A"),
 "N05": ("阶级", "生产关系中的位置，非收入", 1, 4, "A"),
 "N06": ("上层建筑", "国家·法·意识形态", 3, 4, "A"),
 "N07": ("社会形态更替", "阶级斗争是直接动力", 0, 5, "A"),
 "N08": ("商品·劳动二重性", "具体劳动／抽象劳动", 2, 5, "B"),
 "N09": ("价值形式→货币", "交换发展到一定阶段的产物", 2, 6, "B"),
 "N10": ("劳动力成为商品", "货币转化为资本的前提", 2, 7, "B"),
 "N11": ("剩余价值", "绝对／相对；唯一的关键概念", 2, 8, "B"),
 "N12": ("资本积累", "利润率下降趋势·再生产", 2, 9, "B"),
 "N13": ("危机·周期", "生产过剩的相对性", 2, 11, "B"),
 "N14": ("工资·利润·地租·利息", "剩余价值的转化形式", 1, 9, "B"),
 "N15": ("相对过剩人口", "产业后备军", 2, 12, "B"),
 "N16": ("国家＝阶级专政机关", "常备军＋官吏；不可调和", 3, 6, "C"),
 "N17": ("打碎旧国家机器", "不是夺取现成机器", 3, 7, "C"),
 "N18": ("无产阶级专政", "过渡形式，多数对少数", 3, 8, "C"),
 "N19": ("资产阶级民主的限度", "形式普遍，实质专政", 4, 10, "C"),
 "N20": ("垄断·金融资本", "帝国主义五特征", 3, 10, "D"),
 "N21": ("资本输出·世界市场", "瓜分完毕", 3, 11, "D"),
 "N22": ("超额利润→工人贵族", "改良主义的物质基础", 4, 12, "D"),
 "N23": ("不平衡发展", "→ 薄弱环节", 2, 13, "D"),
 "N24": ("民族殖民地问题", "从附属问题升为总问题", 4, 14, "D"),
 "N25": ("先锋队党", "职业革命家组织", 3, 14, "E"),
 "N26": ("统一战线·工农联盟", "战略同盟", 4, 15, "E"),
 "N27": ("革命阶段论", "民主革命→社会主义", 2, 14, "E"),
 "N28": ("群众路线", "从群众中来，到群众中去", 3, 15, "E"),
 "N29": ("生产资料公有化", "生产关系改造", 2, 16, "F"),
 "N30": ("按劳分配＝资产阶级法权", "形式平等，事实不平等", 2, 17, "F"),
 "N31": ("国家消亡", "长期过程，非一次行动", 4, 17, "F"),
 "N32": ("继续革命", "上层建筑领域·防复辟", 2, 18, "F"),
}
def cx(n): return CTR[NODES[n][2]]
def cy(n): return Y0 + (NODES[n][3]-1)*ROW
def rect(n):
    x, y = cx(n), cy(n)
    return (x-NW//2, y-NH//2, x+NW//2, y+NH//2)

E = []  # (src, dst, style, waypoints)
def add(a,b,style="s",wpts=None): E.append((a,b,style,wpts))

add("N01","N02"); add("N01","N03"); add("N02","N04"); add("N03","N04")
add("N04","N05"); add("N04","N06"); add("N05","N07")
# 上层建筑 -> 社会形态：走 r4/r5 之间的上游带（y4+54）
add("N06","N07","w",[(1290, cy("N06")-41),(1290, cy("N06")-64),(440, cy("N06")-64),(440, cy("N07")-41)])
add("N04","N08"); add("N08","N09"); add("N09","N10"); add("N10","N11"); add("N11","N12")
add("N11","N14"); add("N12","N13"); add("N12","N15")
# 阶级 -> 生产关系 的反向旁路（不经剩余价值）
add("N13","N05","w",[(862, cy("N13")-18),(826, cy("N13")-18),(826, cy("N05")+18),(814, cy("N05")+18)])
add("N14","N05")
add("N15","N05","w",[(862, cy("N15")-18),(848, cy("N15")-18),(848, cy("N05")+30),(814, cy("N05")+30)])
add("N06","N16")
# 阶级 -> 国家：下游带 y4+78，从左侧进国家
add("N05","N16","w",[(620, cy("N05")+41),(620, cy("N05")+64),(1174, cy("N05")+64),(1174, cy("N16")),(1194, cy("N16"))])
add("N16","N17"); add("N17","N18")
add("N16","N19","w",[(1478, cy("N16")+10),(1502, cy("N16")+10),(1502, cy("N19")+18),(1526, cy("N19")+18)])
add("N22","N19","w",[(1668, cy("N22")-41),(1668, cy("N19")+41)])
add("N12","N20"); add("N20","N21"); add("N21","N22")
add("N21","N23","w",[(1194, cy("N21")+20),(1170, cy("N21")+20),(1170, cy("N23")),(1146, cy("N23"))])
add("N21","N24")
add("N18","N31","w",[(1478, cy("N18")),(1860, cy("N18")),(1860, cy("N31")),(1810, cy("N31"))])
add("N18","N32","w",[(1336, cy("N18")+41),(1336, cy("N18")+58),(1182, cy("N18")+58),(1182, cy("N32")),(1146, cy("N32"))])
add("N23","N25"); add("N23","N27"); add("N24","N26"); add("N25","N26"); add("N25","N28")
add("N13","N27","w",[(862, cy("N13")+18),(826, cy("N13")+18),(826, cy("N27")),(862, cy("N27"))])
add("N27","N29"); add("N29","N30")
add("N29","N31","w",[(1004, cy("N29")+41),(1004, cy("N29")+62),(1668, cy("N29")+62),(1668, cy("N31")-41)])
add("N30","N32")
add("N05","N32","w",[(530, cy("N05")),(120, cy("N05")),(120, cy("N32")),(862, cy("N32"))])
add("N28","N32","w",[(1336, cy("N28")+41),(1336, cy("N28")+58),(1160, cy("N28")+58),(1160, cy("N32")),(1146, cy("N32"))])
DASH = [("N32","N01")]   # 检验回路


def bez(p0,p1,p2,p3,n=48):
    out=[]
    for i in range(n+1):
        t=i/n; u=1-t
        x=u*u*u*p0[0]+3*u*u*t*p1[0]+3*u*t*t*p2[0]+t*t*t*p3[0]
        y=u*u*u*p0[1]+3*u*u*t*p1[1]+3*u*t*t*p2[1]+t*t*t*p3[1]
        out.append((x,y))
    return out

def round_poly(pts, r=16, n=10):
    if len(pts) < 3: return [pts[0],pts[-1]]
    out=[pts[0]]
    for i in range(1,len(pts)-1):
        a,b,c = pts[i-1],pts[i],pts[i+1]
        v1=(a[0]-b[0],a[1]-b[1]); v2=(c[0]-b[0],c[1]-b[1])
        l1=math.hypot(*v1); l2=math.hypot(*v2)
        if l1<1 or l2<1: out.append(b); continue
        rr=min(r,l1/2,l2/2)
        p_a=(b[0]+v1[0]/l1*rr, b[1]+v1[1]/l1*rr)
        p_c=(b[0]+v2[0]/l2*rr, b[1]+v2[1]/l2*rr)
        out.append(p_a)
        for k in range(1,n):
            t=k/n; u=1-t
            out.append((u*u*p_a[0]+2*u*t*b[0]+t*t*p_c[0], u*u*p_a[1]+2*u*t*b[1]+t*t*p_c[1]))
        out.append(p_c)
    out.append(pts[-1])
    return out

def path_for(a,b,style,wpts):
    if style=="w": return round_poly(wpts)
    x1,y1=cx(a),cy(a); x2,y2=cx(b),cy(b)
    r1,r2=rect(a),rect(b)
    if x1==x2: return [(x1,r1[3]),(x2,r2[1])]
    return bez((x1,r1[3]),(x1,r1[3]+0.45*(r2[1]-r1[3])),(x2,r2[1]-0.45*(r2[1]-r1[3])),(x2,r2[1]))

def hits(path, a, b):
    bad=[]
    for n in NODES:
        if n in (a,b): continue
        L,T,R,B=rect(n); L+=4;T+=4;R-=4;B-=4
        for (x,y) in path:
            if L<=x<=R and T<=y<=B: bad.append(n); break
    return bad

def arrow(d,p_from,p_to,color,size=11):
    ang=math.atan2(p_to[1]-p_from[1], p_to[0]-p_from[0])
    a1=ang+math.radians(152); a2=ang-math.radians(152)
    d.polygon([p_to,
               (p_to[0]+size*math.cos(a1), p_to[1]+size*math.sin(a1)),
               (p_to[0]+size*math.cos(a2), p_to[1]+size*math.sin(a2))], fill=color)

def dashline(d,p,color,step=14,on=0.55,w=2):
    for i in range(len(p)-1):
        x1,y1=p[i]; x2,y2=p[i+1]; L=math.hypot(x2-x1,y2-y1)
        if L<1: continue
        n=max(1,int(L//step)+1)
        for k in range(n):
            t0=k*step/L; t1=min((k*step+step*on)/L,1.0)
            if t0>=1: break
            d.line([(x1+(x2-x1)*t0,y1+(y2-y1)*t0),(x1+(x2-x1)*t1,y1+(y2-y1)*t1)],fill=color,width=w)

CAP = [
 ("怎么读这张图", f_mid, INK),
 ("竖着读：越往下越具体。商品比生产关系具体，", f_cap, (70,66,60)),
 ("工资比剩余价值具体。", f_cap, (70,66,60)),
 ("横着读：左支管阶级怎样被组织成国家，右支管", f_cap, (70,66,60)),
 ("资本怎样长成世界体系，两支在底部合流。", f_cap, (70,66,60)),
 ("剩余价值（N11）绕得过去：经危机也能接上阶级。", f_cap, (154,91,30)),
 ("那条旁路就是消费不足论与比例失调论的入口。", f_cap, (154,91,30)),
 ("生产关系（N04）绕不过去：删掉它，方法与生产力", f_cap, (140,43,40)),
 ("两格和其余 28 格断开。", f_cap, (140,43,40)),
 ("反作用不画成边，一条虚线也不给：方向相反，", f_cap, (110,106,100)),
 ("画上去只会和推导边叠成一片。", f_cap, (110,106,100)),
 ("生产力→上层建筑不画直边：那条直边就是机械", f_cap, (110,106,100)),
 ("决定论与唯生产力论的入口。", f_cap, (110,106,100)),
]

def render(out="/workspace/马克思主义体系/07-宏观拓扑/马列主义-宏观拓扑.png"):
    img=Image.new("RGB",(W,H),PAPER); d=ImageDraw.Draw(img)
    d.text((100,86),"马列主义：宏观拓扑",font=f_big,fill=INK)
    d.text((100,152),"一个起点 · 一个咽喉 · 两条支干 · 一条回路",font=f_mid,fill=(70,66,60))
    d.text((100,192),"32 个范畴 / 44 条推导边 / 源点 1 个 / 割点 1 个（删 N04 后断成 3 + 28）",font=f_tiny,fill=GREY)
    for a,b,s,w in E:
        col=G[NODES[a][4]][0]; p=path_for(a,b,s,w)
        d.line(p,fill=col,width=2,joint="curve")
        arrow(d,p[max(0,len(p)-6)],p[-1],col)
    for a,b in DASH:
        col=(110,106,100)
        p=round_poly([(1146,cy("N32")-10),(1880,cy("N32")-10),(1880,cy("N01")+10),(1146,cy("N01")+10)],r=26)
        dashline(d,p,col); arrow(d,p[max(0,len(p)-6)],p[-1],col)
    for n,(l1,l2,col,row,grp) in NODES.items():
        L,T,R,B=rect(n); edge,fill=G[grp]; cut=(n=="N04")
        d.rounded_rectangle([L,T,R,B],radius=10,fill=fill,outline=edge,width=(5 if cut else 2))
        if cut: d.rounded_rectangle([L-9,T-9,R+9,B+9],radius=14,outline=edge,width=2)
        tw=d.textlength(l1,font=f_node); d.text(((L+R)/2-tw/2, T+15), l1, font=f_node, fill=INK)
        tw=d.textlength(l2,font=f_tiny); d.text(((L+R)/2-tw/2, B-30), l2, font=f_tiny, fill=(96,92,86))
    # 旁注
    for (x,y,txt,fs,cc) in [
        (1150, cy("N01")-100, "唯一源点：全图由这一格生成", f_tiny, (47,79,111)),
        (1150, cy("N01")-70,  "没有第二个起点", f_tiny, (47,79,111)),
        (556,  cy("N07")+82,  "旁路：不经剩余价值，", f_tiny, (154,91,30)),
        (556,  cy("N07")+112, "危机也能接上阶级——", f_tiny, (154,91,30)),
        (556,  cy("N07")+142, "庸俗化就走这条线。", f_tiny, (154,91,30)),
        (1722, cy("N22")-80,  "回溯", f_tiny, (91,58,114)),
        (1200, cy("N32")-58,  "—— 实践检验理论的回路", f_tiny, (110,106,100)),
    ]:
        d.text((x,y),txt,font=fs,fill=cc)
    # 读法
    x0,y0=150,1520
    d.line([(x0-22,y0-8),(x0-22,y0+len(CAP)*34+6)],fill=(206,198,184),width=3)
    for i,(t,fs,cc) in enumerate(CAP):
        d.text((x0,y0+i*34),t,font=fs,fill=cc)
    # 图例
    ly=H-206
    d.line([(100,ly-24),(W-100,ly-24)],fill=(214,208,196),width=1)
    names={"A":"地基·方法·总模型","B":"政治经济学批判","C":"国家与革命","D":"帝国主义","E":"战略与组织","F":"过渡·继续革命"}
    for i,k in enumerate("ABCDEF"):
        x=100+(i%3)*580; y=ly+(i//3)*46
        d.rounded_rectangle([x,y+3,x+34,y+25],radius=4,fill=G[k][1],outline=G[k][0],width=2)
        d.text((x+46,y+1),names[k],font=f_tiny,fill=INK)
    d.text((100,H-84),"实线＝推导方向（由上往下越来越具体）　双框＝割点：删掉它，全图断成两半　箭头所指＝被推导出来的东西",font=f_tiny,fill=(70,66,60))
    d.text((100,H-52),"图的边界：它给的是范畴之间的依赖关系，不给时间表，也不替代军事、技术、管理这些具体科学。",font=f_tiny,fill=(140,43,40))
    img.save(out); print("saved",out,img.size)

if __name__=="__main__":
    if "check" in sys.argv:
        for a,b,s,w in E:
            h=hits(path_for(a,b,s,w),a,b)
            if h: print(f"穿框 {a}->{b}: {h}")
        print("边数", len(E))
    else:
        render()
