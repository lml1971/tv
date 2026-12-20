# -*- coding: utf-8 -*-
"""频道字典：用来"盲猜"同类节目，并把频道标识翻译成中文名。"""

import re

# 央视
CCTV = {
    "CCTV-1": "CCTV-1 综合",
    "CCTV-2": "CCTV-2 财经",
    "CCTV-3": "CCTV-3 综艺",
    "CCTV-4": "CCTV-4 中文国际",
    "CCTV-5": "CCTV-5 体育",
    "CCTV-5+": "CCTV-5+ 体育赛事",
    "CCTV-6": "CCTV-6 电影",
    "CCTV-7": "CCTV-7 国防军事",
    "CCTV-8": "CCTV-8 电视剧",
    "CCTV-9": "CCTV-9 纪录",
    "CCTV-10": "CCTV-10 科教",
    "CCTV-11": "CCTV-11 戏曲",
    "CCTV-12": "CCTV-12 社会与法",
    "CCTV-13": "CCTV-13 新闻",
    "CCTV-14": "CCTV-14 少儿",
    "CCTV-15": "CCTV-15 音乐",
    "CCTV-16": "CCTV-16 奥林匹克",
    "CCTV-17": "CCTV-17 农业农村",
    "CCTV-4K": "CCTV-4K 超高清",
    "CCTV-8K": "CCTV-8K 超高清",
}

# 省级卫视
WEISHI = {
    "DONGFANG": "东方卫视",
    "HUNAN": "湖南卫视",
    "ZHEJIANG": "浙江卫视",
    "JIANGSU": "江苏卫视",
    "BEIJING": "北京卫视",
    "ANHUI": "安徽卫视",
    "SHANDONG": "山东卫视",
    "TIANJIN": "天津卫视",
    "CHONGQING": "重庆卫视",
    "SHENZHEN": "深圳卫视",
    "GUANGDONG": "广东卫视",
    "DONGNAN": "东南卫视",
    "HUBEI": "湖北卫视",
    "HENAN": "河南卫视",
    "HEBEI": "河北卫视",
    "SHANXI": "山西卫视",
    "SHAANXI": "陕西卫视",
    "HEILONGJIANG": "黑龙江卫视",
    "JILIN": "吉林卫视",
    "LIAONING": "辽宁卫视",
    "JIANGXI": "江西卫视",
    "SICHUAN": "四川卫视",
    "YUNNAN": "云南卫视",
    "GUIZHOU": "贵州卫视",
    "GUANGXI": "广西卫视",
    "GANSU": "甘肃卫视",
    "HAINAN": "海南卫视",
    "NINGXIA": "宁夏卫视",
    "QINGHAI": "青海卫视",
    "XIZANG": "西藏卫视",
    "TIBET": "西藏卫视",
    "XINJIANG": "新疆卫视",
    "NEIMENGGU": "内蒙古卫视",
    "NEIMENG": "内蒙古卫视",
    "INNERMONGOLIA": "内蒙古卫视",
    "YANBIAN": "延边卫视",
    "BINGTUAN": "兵团卫视",
    "SANSHA": "三沙卫视",
    "XIAMEN": "厦门卫视",
    "NANFANG": "南方卫视",
    "FENGHUANG": "凤凰卫视",
    "AOMEN": "澳门卫视",
    "LIANHUADAO": "莲花卫视",
}

# 城市 / 地方台
CITY = {
    "GUANGZHOU": "广州综合",
    "HANGZHOU": "杭州综合",
    "NANJING": "南京新闻综合",
    "SUZHOU": "苏州新闻综合",
    "WUXI": "无锡新闻综合",
    "CHANGZHOU": "常州新闻综合",
    "NANTONG": "南通新闻综合",
    "XUZHOU": "徐州新闻综合",
    "YANGZHOU": "扬州新闻综合",
    "ZHENJIANG": "镇江新闻综合",
    "NINGBO": "宁波新闻综合",
    "WENZHOU": "温州新闻综合",
    "SHAOXING": "绍兴新闻综合",
    "JINHUA": "金华新闻综合",
    "JIAXING": "嘉兴新闻综合",
    "HUZHOU": "湖州新闻综合",
    "TAIZHOU": "台州新闻综合",
    "QINGDAO": "青岛新闻综合",
    "JINAN": "济南新闻综合",
    "YANTAI": "烟台新闻综合",
    "WEIHAI": "威海新闻综合",
    "WEIFANG": "潍坊新闻综合",
    "ZIBO": "淄博新闻综合",
    "LINYI": "临沂新闻综合",
    "JINING": "济宁新闻综合",
    "DALIAN": "大连新闻综合",
    "SHENYANG": "沈阳新闻综合",
    "CHANGCHUN": "长春新闻综合",
    "HARBIN": "哈尔滨新闻综合",
    "ZHENGZHOU": "郑州新闻综合",
    "LUOYANG": "洛阳新闻综合",
    "WUHAN": "武汉新闻综合",
    "YICHANG": "宜昌新闻综合",
    "XIANGYANG": "襄阳新闻综合",
    "CHANGSHA": "长沙新闻综合",
    "CHENGDU": "成都新闻综合",
    "MIANYANG": "绵阳新闻综合",
    "LUZHOU": "泸州新闻综合",
    "KUNMING": "昆明新闻综合",
    "GUIYANG": "贵阳新闻综合",
    "ZUNYI": "遵义新闻综合",
    "NANCHANG": "南昌新闻综合",
    "GANZHOU": "赣州新闻综合",
    "JIUJIANG": "九江新闻综合",
    "HEFEI": "合肥新闻综合",
    "FUZHOU": "福州新闻综合",
    "QUANZHOU": "泉州新闻综合",
    "ZHANGZHOU": "漳州新闻综合",
    "XIAN": "西安新闻综合",
    "TAIYUAN": "太原新闻综合",
    "SHIJIAZHUANG": "石家庄新闻综合",
    "TANGSHAN": "唐山新闻综合",
    "BAODING": "保定新闻综合",
    "HOHHOT": "呼和浩特新闻综合",
    "BAOTOU": "包头新闻综合",
    "LANZHOU": "兰州新闻综合",
    "XINING": "西宁新闻综合",
    "YINCHUAN": "银川新闻综合",
    "URUMQI": "乌鲁木齐新闻综合",
    "LHASA": "拉萨新闻综合",
    "NANNING": "南宁新闻综合",
    "GUILIN": "桂林新闻综合",
    "HAIKOU": "海口新闻综合",
    "ZHUHAI": "珠海新闻综合",
    "FOSHAN": "佛山新闻综合",
    "DONGGUAN": "东莞新闻综合",
    "SHANTOU": "汕头新闻综合",
    "HUIZHOU": "惠州新闻综合",
    "ZHONGSHAN": "中山新闻综合",
    "DATONG": "大同新闻综合",
}

# 其他常见频道
SPECIAL = {
    "CGTN": "CGTN",
    "CGTN-DOCUMENTARY": "CGTN 纪录",
    "CGTN-DOC": "CGTN 纪录",
    "CGTN-RECORD": "CGTN 纪录",
    "CGTN-RUSSIAN": "CGTN 俄语",
    "CGTN-SPANISH": "CGTN 西语",
    "CGTN-FRENCH": "CGTN 法语",
    "CGTN-ARABIC": "CGTN 阿语",
    "KAKU": "卡酷少儿",
    "JIAJIA": "嘉佳卡通",
    "YOUMAN": "优漫卡通",
    "JINYING": "金鹰卡通",
    "HAHA": "哈哈炫动",
    "QUESUO": "求索纪录",
    "JISHI": "纪实人文",
    "CHAGUANDAO": "茶频道",
    "KUAILECHUIDIAO": "快乐垂钓",
    "TIANYUAN": "天元围棋",
    "LAOGUSHI": "老故事",
    "HUANQIULVYOU": "环球旅游",
    "CHEMI": "车迷频道",
    "XIQU": "戏曲频道",
    "YINYUE": "音乐现场",
    "DIANYING": "电影频道",
    "TIYU": "体育频道",
    "SHAOER": "少儿频道",
}

GROUPS = [
    ("央视", CCTV),
    ("卫视", WEISHI),
    ("地方", CITY),
    ("其他", SPECIAL),
]


def normalize_core(core):
    """把 CCTV1 / cctv-1 这类写法归一成字典里的 CCTV-1。"""
    if not core:
        return core
    upper = core.upper()
    for _, table in GROUPS:
        for k in table:
            if k.upper() == upper:
                return k
    m = re.match(r"^CCTV[_\-]?(\d{1,2}\+?)$", upper)
    if m:
        candidate = "CCTV-" + m.group(1)
        if candidate in CCTV:
            return candidate
    return core


def display_name(core):
    """把频道标识翻译成中文名，未收录时原样返回。"""
    if core and core.isdigit():
        try:
            return "频道 %d" % int(core)
        except ValueError:
            return "频道 %s" % core
    core = normalize_core(core)
    if core in CCTV:
        return CCTV[core]
    cu = core.upper()
    for table in (CCTV, WEISHI, CITY, SPECIAL):
        for k, v in table.items():
            if k.upper() == cu:
                return v
    return core


def group_of(core):
    core = normalize_core(core)
    cu = core.upper()
    for name, table in GROUPS:
        for k in table:
            if k.upper() == cu:
                return name
    return "其他"


def all_cores():
    cores = []
    for _, table in GROUPS:
        for k in table:
            if k not in cores:
                cores.append(k)
    return cores


_OCR_NOISE = {
    "CCTV", "HD", "FHD", "UHD", "4K", "8K", "高清", "超清", "蓝光",
    "直播", "频道", "电视", "电视台", "广告", "电视剧", "电影", "新闻",
    "综艺", "体育", "财经", "纪录", "纪录片", "少儿", "音乐", "综合",
    "正在播出", "节目预告", "敬请收看",
}


def recognize_ocr(lines):
    """把 OCR 出来的几行文字归一成频道名，返回 (显示名, 分组) 或 None。"""
    parts = []
    all_parts = []
    for line in lines or []:
        text = re.sub(r"[\s|｜·•]+", "", str(line or ""))
        text = text.strip("_-—:：,，.。")
        if not text:
            continue
        all_parts.append(text)
        if text.upper() not in _OCR_NOISE:
            parts.append(text)
    if not all_parts:
        return None

    compact = "".join(all_parts)
    upper = compact.upper()
    best = None
    for core in all_cores():
        display = display_name(core)
        if display.startswith("频道 "):
            continue
        tokens = {
            core.replace("-", "").replace("_", "").upper(),
            display.replace(" ", "").upper(),
        }
        for token in tokens:
            if len(token) >= 4 and token in upper:
                if best is None or len(token) > best[0]:
                    best = (len(token), core)
    if best is not None:
        core = best[1]
        return display_name(core), group_of(core)

    # 台标只 OCR 出「CCTV」和「综合」时，按 CCTV 频道的中文后缀补全
    if "CCTV" in upper:
        for core in all_cores():
            display = display_name(core)
            if " " not in display:
                continue
            suffix = display.split(" ", 1)[1]
            if len(suffix) >= 2 and suffix in compact:
                return display, group_of(core)

    if not parts:
        return None
    raw = " ".join(parts)
    if 2 <= len(raw) <= 18 and re.search(r"[\u4e00-\u9fffA-Za-z]", raw):
        return raw, "其他"
    return None


def natural_key(text):
    """让 CCTV-2 排在 CCTV-10 前面。"""
    parts = re.split(r"(\d+)", text or "")
    return tuple((0, int(part)) if part.isdigit() else (1, part.lower())
                 for part in parts if part)
