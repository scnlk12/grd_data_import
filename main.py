import threading
import time
from datetime import datetime, timedelta
from typing import Type

import yaml

from sqlalchemy import create_engine, Column, String, Integer, Text, DateTime, Boolean, null, Float
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker

from config import LogConfig
from logger import Logger
from wrapper import async_function

# 常量
DATA_NAME = 'data'


class Cache:
    """缓存"""

    def __init__(self):
        self._pool = {}
        self._lock = threading.RLock()

    def add(self, k, v=None):
        self._lock.acquire()
        self._pool[k] = v
        self._lock.release()

    def contains(self, k):
        return k in self._pool

    def get(self, k):
        return self._pool[k]


# 日志
def get_logger():
    l: Logger = Logger()
    with open('config.yml', 'r', encoding='utf8') as f:
        config_dict = yaml.safe_load(f)
        config = LogConfig()
        config.load_data_from_dict(config_dict['log_config'])
        l.load_config(config)
    l.start()
    l.info('配置加载完成')
    return l


logger = get_logger()
cache: Cache = Cache()
lock = threading.RLock()
total_num: int = 0
active_thread: list[datetime | None] = []
# 数据库连接
try:
    # 使用pymysql
    source_engine = create_engine('mysql+pymysql://root:123456@127.0.0.1:3306/data_2025')
    target_engine = create_engine('mysql+pymysql://root:123456@127.0.0.1:3306/guide')
    Base = declarative_base()
except Exception as e:
    print(e)
    logger.error('数据库连接失败')
    logger.stop()
    exit(1)


class Zhinan(Base):
    """指南实体类"""
    __tablename__ = 'zhinan'

    id = Column(Integer, primary_key=True, autoincrement=True)  # 自增id
    zhinan_number = Column(String(256), nullable=False)  # 指南编号（唯一）
    zhinan_zh_name = Column(Text)  # 指南中文名称
    zhinan_en_name = Column(Text)  # 指南英文名称
    maker = Column(Text)
    publish_date = Column(String(128))  # 发布日期
    origin_link = Column(Text)  # 原始链接
    is_nominate = Column(Boolean, default=False)
    is_en = Column(Boolean, default=True)  # 是否为英文文章
    disease_type = Column(String(128))  # 疾病类型
    department = Column(String(128))
    unit = Column(String(128))
    nominate_expert = Column(String(128))
    YMT_department = Column(String(128))
    source = Column(String(128))  # 源链接
    zhinan_map_number = Column(String(128))
    gb_code = Column(String(128))
    gb_name = Column(String(128))
    publish_year = Column(String(64))  # 发表年份
    doi = Column(String(128))  # doi
    map_number = Column(String(256))
    wos = Column(String(256))  # wos号
    pmid = Column(String(256))  # pmid
    creator_id = Column(Integer)
    creator_name = Column(String(128))
    modifier_id = Column(Integer)
    modifier_name = Column(String(128))
    gmt_create = Column(DateTime, nullable=False)
    gmt_modified = Column(DateTime)


class ZhinanMakerRef(Base):
    __tablename__ = 'zhinan_maker_ref'

    id = Column(Integer, primary_key=True, autoincrement=True)
    zhinan_number = Column(String(256), nullable=False)  # 指南编号
    maker_zh = Column(Text, nullable=False)
    maker_en = Column(Text, nullable=False)
    creator_id = Column(Integer)
    creator_name = Column(String(128))
    modifier_id = Column(Integer)
    modifier_name = Column(String(128))
    gmt_create = Column(DateTime, nullable=False)
    gmt_modified = Column(DateTime)


class ZhinanDiscipline(Base):
    __tablename__ = 'zhinan_discipline'

    id = Column(Integer, primary_key=True, autoincrement=True)
    zhinan_number = Column(String(256), nullable=False)  # 指南编号
    discipline = Column(String(128), nullable=False)  # 学科
    creator_id = Column(Integer)
    creator_name = Column(String(128))
    modifier_id = Column(Integer)
    modifier_name = Column(String(128))
    gmt_create = Column(DateTime, nullable=False)
    gmt_modified = Column(DateTime)


class ZhinanPaperRef(Base):
    __tablename__ = 'zhinan_paper_ref'

    id = Column(Integer, primary_key=True, autoincrement=True)
    zhinan_number = Column(String(256))  # 指南编号
    paper_ut = Column(String(512))  # paper的ut号
    creator_id = Column(Integer)
    creator_name = Column(String(128))
    modifier_id = Column(Integer)
    modifier_name = Column(String(128))
    gmt_create = Column(DateTime, nullable=False)
    gmt_modified = Column(DateTime)


class Paper(Base):
    __tablename__ = 'paper'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ut = Column(String(512), nullable=False)  # ut号
    en_title = Column(Text)  # 英文标题
    zh_title = Column(Text)  # 中文标题
    is_en = Column(Boolean, default=True)  # 是否是英文
    agent = Column(String(512))
    # rp_fullname = Column(Text)  # 通讯作者
    # rp_address = Column(Text)  # 通讯作者地址
    doi = Column(String(512))  # doi
    is_high_cite = Column(Boolean, default=False)
    publish_year = Column(Integer)  # 发表年
    pmid = Column(String(512))  # pmid
    department = Column(String(512))
    keywords_plus = Column(String(512))  # 关键词
    paper_abstract = Column(Text)  # 摘要
    addresses = Column(Text)
    document_type = Column(String(512))
    journal = Column(String(512))  # 杂志
    creator_id = Column(Integer)
    creator_name = Column(String(128))
    modifier_id = Column(Integer)
    modifier_name = Column(String(128))
    gmt_create = Column(DateTime, nullable=False)
    gmt_modified = Column(DateTime)


class PaperAuthorIndistinguishable(Base):
    __tablename__ = 'paper_author_indistinguishable'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ut = Column(String(512), nullable=False)  # ut号


class PaperAuthorAgent(Base):
    __tablename__ = 'paper_author_agent'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ut = Column(String(512))
    author_id = Column(Integer)
    agent = Column(Text)


class PaperAuthorRef(Base):
    __tablename__ = 'paper_author_ref'

    id = Column(Integer, primary_key=True, autoincrement=True)
    paper_ut = Column(String(512))
    author_zh_name = Column(String(256))
    author_en_name = Column(String(256))
    author_type = Column(String(512))
    author_agent = Column(String(512))
    author_address = Column(Text)
    creator_id = Column(Integer)
    creator_name = Column(String(128))
    modifier_id = Column(Integer)
    modifier_name = Column(String(128))
    gmt_create = Column(DateTime, nullable=False)
    gmt_modified = Column(DateTime)


class PaperRpRef(Base):
    __tablename__ = 'paper_rp_ref'

    id = Column(Integer, primary_key=True, autoincrement=True)
    paper_ut = Column(String(512), nullable=False)
    rp_fullname = Column(Text)
    rp_address = Column(Text)
    modifier_id = Column(Integer)
    modifier_name = Column(String(128))
    gmt_create = Column(DateTime, nullable=False)
    gmt_modified = Column(DateTime)


class PaperDiscipline(Base):
    __tablename__ = 'paper_discipline'

    id = Column(Integer, primary_key=True, autoincrement=True)
    paper_ut = Column(String(512), nullable=False)
    discipline = Column(String(128), nullable=False)
    creator_id = Column(Integer)
    creator_name = Column(String(128))
    modifier_id = Column(Integer)
    modifier_name = Column(String(128))
    gmt_create = Column(DateTime, nullable=False)
    gmt_modified = Column(DateTime)


class InternationalAuthoritativeReference(Base):
    __tablename__ = '中文指南指南参考文献_sci_wos_中文_author_拆分'

    NewDATAID = Column(Integer, primary_key=True, nullable=False, default='0')  # 主码
    guideNo = Column(Text)
    作者数 = Column(Text)
    作者类型 = Column(Text)
    作者 = Column(Text)
    作者地址 = Column(Text)
    author_fen = Column(Text)
    address_fen = Column(Text)
    address_location = Column(Text)
    AU1 = Column(Text)
    RPALL = Column(Text)
    rp_fullname = Column(Text)
    处理时间 = Column(String(225), default=null)
    word_contain = Column(Text)
    word_notcontain = Column(Text)
    表征词 = Column(Text)
    排除词 = Column(String(225))
    是否纳入 = Column(String(225))
    DATAID = Column(Integer, default=null)
    PM = Column(Text)
    PT = Column(String(100), default=null)
    AU = Column(Text)
    AF = Column(Text)
    TI = Column(String(2000), default=null)
    SO = Column(Text)
    LA = Column(String(100), default=null)
    DT = Column(String(500), default=null)
    DE = Column(String(3000), default=null)
    ID = Column(String(2000), nullable=False, default='')
    AB = Column(Text)
    AB_CN = Column(Text)
    AB_qie = Column(Text)
    C1 = Column(Text)
    RP = Column(Text)
    EM = Column(Text)
    CR = Column(Text)
    NR = Column(String(100), default=null)
    # QW = Column(Integer, default=null)
    Z9 = Column(String(100), default=null)
    PU = Column(String(1000), default=null)
    PI = Column(String(1000), default=null)
    PA = Column(String(1000), default=null)
    SN = Column(String(100), default=null)
    J9 = Column(String(100), default=null)
    JI = Column(String(100), default=null)
    PD = Column(String(100), default=null)
    PY = Column(String(50), default=null)
    VL = Column(String(50), default=null)
    IS1 = Column(String(50), default=null)
    BP = Column(String(50), default=null)
    EP = Column(String(50), default=null)
    DI = Column(String(1000), default=null)
    PG = Column(String(50), default=null)
    WC = Column(String(2000), default=null)
    SC = Column(String(500), default=null)
    GA = Column(String(500), default=null)
    UT = Column(String(255), default=null)
    CA = Column(Text)
    PN = Column(String(500), default=null)
    SU = Column(String(100), default=null)
    SI = Column(String(100), default=null)
    AR = Column(String(1000), default=null)
    FU = Column(Text)
    FX = Column(Text)
    HC = Column(String(255), default=null)
    txtSetNo = Column(Text)
    TXTname = Column(Text)
    TI_CN = Column(Text)
    TI_CN_KW = Column(Text)
    DE_CN = Column(Text)
    DE_CN_KW = Column(Text)
    C1_Address = Column(Text)
    RP_Address = Column(Text)
    C1_dept = Column(Text)
    RP_dept = Column(Text)
    C1_author = Column(String(255), default=null)
    RP_author = Column(String(255), default=null)
    HospID = Column(Integer, default=null)
    HOSPname = Column(Text)
    cn_name = Column(Text)
    IF_float = Column(Float, default=null)
    isHOSP = Column(Integer, default=null)
    Fenqu = Column(Integer, default=null)
    DeptNAME = Column(String(225))
    c1gb_code_dept_old = Column(String(225))
    c1gb_name_dept_old = Column(String(225))
    gb_code_content_old = Column(String(225))
    gb_name_content_old = Column(String(225))
    gb_code_old = Column(String(225))
    gb_name_old = Column(String(225))
    rpgb_code_dept_old = Column(String(225))
    rpgb_name_dept_old = Column(String(225))
    hospaddress_c1 = Column(Text)
    hospaddress_rp = Column(Text)
    hospaddress_c1_other = Column(Text)
    hospaddress_rp_other = Column(Text)
    chexiao = Column(Integer, default='0')
    leixing = Column(String(255), default='sci')
    ispipei = Column(Integer, default='0')
    ishosppipei = Column(Integer, default=null)
    istcm = Column(Integer, default='0')
    c1gb_code_dept = Column(String(255), default='')
    c1gb_name_dept = Column(String(255), default='')
    rpgb_code_dept = Column(String(255), default='')
    # 科室 = Column(String(255), default='')
    指南编号 = Column(Text)
    指南编号old = Column(Text)
    指南中文名称 = Column(Text)
    指南制定者 = Column(Text)
    # 指南编号_去重 = Column(Text)
    gb_name = Column(Text)
    gb_codeold = Column(Text)
    gb_nameold = Column(Text)
    gb_name_content = Column(Text)
    gb_code_content = Column(Text)
    gb_code_zhuankeHosp = Column(Text)
    gb_name_zhuankeHosp = Column(Text)
    city = Column(String(255), default=null)
    unique_char = Column(String(255), default='')
    TI_CN_DE_CN_AB_CN = Column(Text)
    TI_CNandDE_CN = Column(Text)
    国际指南ut号 = Column(String(255), default='')
    单位署名 = Column(String(255), default=null)
    isESI_HighCited = Column(Integer, default=null)
    isfack = Column(Integer, default=null)
    impactfactor = Column(String(255), default=null)
    gbcodeEqualsgbname = Column(String(255))


class InternationalAuthoritativeGuidelines(Base):
    __tablename__ = '国际权威指南列表_未拆分学会'

    唯一指南编号 = Column(String(255), primary_key=True, nullable=False)
    原文链接 = Column(Text, nullable=True)
    指南学科 = Column(Text, nullable=True)
    中文名称 = Column(Text, nullable=True)
    英文名称 = Column(Text, nullable=True)
    制定者 = Column(Text, nullable=True)
    发布日期 = Column(Text, nullable=True)
    发布年份 = Column(Text, nullable=True)
    数据库是否纳入 = Column(String(255), nullable=True)


class InternationalAuthoritativeGuidelinesSplit(Base):
    __tablename__ = '国际权威指南列表_拆分学会'

    id = Column(Integer, primary_key=True, autoincrement=True)
    唯一指南编号 = Column(String(255), primary_key=True, nullable=False)
    原文链接 = Column(Text, nullable=True)
    指南学科 = Column(Text, nullable=True)
    中文名称 = Column(Text, nullable=True)
    英文名称 = Column(Text, nullable=True)
    制定者 = Column(Text, nullable=True)
    制定者_中文规范 = Column(Text, nullable=True)
    制定者_英文规范 = Column(Text, nullable=True)
    是否多学会 = Column(Text, nullable=True)
    发布日期 = Column(Text, nullable=True)
    发布年份 = Column(Text, nullable=True)


def insert_rp(origin_data: Type[InternationalAuthoritativeReference], ut: str, session):
    paper_rp = PaperRpRef(
        paper_ut=ut,
        rp_fullname=origin_data.rp_fullname,
        rp_address=origin_data.RP_Address,
        gmt_create=datetime.now(),
        gmt_modified=datetime.now()
    )
    if paper_rp.rp_fullname is not None:
        paper_rp.rp_fullname = paper_rp.rp_fullname.strip()
    if paper_rp.rp_address is not None:
        paper_rp.rp_address = paper_rp.rp_address.strip()
    session.add(paper_rp)


def insert_author(origin_data: Type[InternationalAuthoritativeReference], ut: str, session, insert_mod: bool = True):
    """添加作者"""
    # 对于无法区分作者的数据使用C1字段作为地址
    if origin_data.author_fen == '无法区分作者' or origin_data.author_fen == '无地址':
        if insert_mod:
            for author in origin_data.AU.split(';'):
                author = author.strip()
                paper_author = PaperAuthorRef(
                    paper_ut=ut,
                    author_en_name=author,
                    author_type=origin_data.作者类型,
                    author_address=origin_data.C1,
                    author_agent=origin_data.HOSPname,
                    gmt_create=datetime.now(),
                    gmt_modified=datetime.now()
                )
                if paper_author.paper_ut is not None:
                    paper_author.paper_ut = paper_author.paper_ut.strip()
                if paper_author.author_en_name is not None:
                    paper_author.author_en_name = paper_author.author_en_name.strip()
                if paper_author.author_address is not None:
                    paper_author.author_address = paper_author.author_address.strip()
                session.add(paper_author)
        if origin_data.HOSPname is not None and origin_data.HOSPname.strip() != '':
            # 存入机构，这里无法区分的时候不存author_id
            paper_author_agent = PaperAuthorAgent()
            paper_author_agent.agent = origin_data.HOSPname
            paper_author_agent.ut = ut
            session.add(paper_author_agent)
    else:
        paper_author = PaperAuthorRef(
            paper_ut=ut,
            author_en_name=origin_data.author_fen,
            author_type=origin_data.作者类型,
            author_address=origin_data.作者地址,
            author_agent=origin_data.HOSPname,
            gmt_create=datetime.now(),
            gmt_modified=datetime.now()
        )
        if paper_author.paper_ut is not None:
            paper_author.paper_ut = paper_author.paper_ut.strip()
        if paper_author.author_en_name is not None:
            paper_author.author_en_name = paper_author.author_en_name.strip()
        if paper_author.author_address is not None:
            paper_author.author_address = paper_author.author_address.strip()
        session.add(paper_author)
        session.flush()
        if origin_data.HOSPname is not None and origin_data.HOSPname.strip() != '':
            # 存入机构
            paper_author_agent = PaperAuthorAgent()
            paper_author_agent.agent = origin_data.HOSPname
            paper_author_agent.author_id = paper_author.id
            paper_author_agent.ut = ut
            session.add(paper_author_agent)


def insert_other_data(origin_data: Type[InternationalAuthoritativeReference], paper_data: Paper | Type[Paper], session):
    """插入论文的指南对应关系、科室对应关系"""
    # 插入对应的指南论文关系
    if origin_data.指南编号 is not None and origin_data.指南编号 != '':
        zhinan_number_list = origin_data.指南编号.split(';')
        for zhinan_number in list(set(zhinan_number_list)):
            zhinan_paper_ref = ZhinanPaperRef(
                zhinan_number=zhinan_number,
                paper_ut=paper_data.ut,
                gmt_create=datetime.now(),
                gmt_modified=datetime.now(),
            )
            if zhinan_paper_ref.paper_ut is not None:
                zhinan_paper_ref.paper_ut = zhinan_paper_ref.paper_ut.strip()
            if zhinan_paper_ref.zhinan_number is not None:
                zhinan_paper_ref.zhinan_number = zhinan_paper_ref.zhinan_number.strip()
            session.add(zhinan_paper_ref)
    # 插入对应的学科
    # if origin_data.科室 is not None and origin_data.科室 != '':
    #     department_list = origin_data.科室.split(';')
    #     for department in list(set(department_list)):
    #         paper_discipline = PaperDiscipline(
    #             paper_ut=paper_data.ut,
    #             discipline=department,
    #             gmt_create=datetime.now(),
    #             gmt_modified=datetime.now()
    #         )
    #         if paper_discipline.paper_ut is not None:
    #             paper_discipline.paper_ut = paper_discipline.paper_ut.strip()
    #         if paper_discipline.discipline is not None:
    #             paper_discipline.discipline = paper_discipline.discipline.strip()
    #         session.add(paper_discipline)


def strip_paper(paper: Paper | Type[Paper]):
    if paper.ut is not None:
        paper.ut = paper.ut.strip()
    if paper.en_title is not None:
        paper.en_title = paper.en_title.strip()
    if paper.zh_title is not None:
        paper.zh_title = paper.zh_title.strip()
    if paper.agent is not None:
        paper.agent = paper.agent.strip()
    if paper.doi is not None:
        paper.doi = paper.doi.strip()
    if paper.pmid is not None:
        paper.pmid = paper.pmid.strip()
    if paper.department is not None:
        paper.department = paper.department.strip()
    if paper.keywords_plus is not None:
        paper.keywords_plus = paper.keywords_plus.strip()
    if paper.paper_abstract is not None:
        paper.paper_abstract = paper.paper_abstract.strip()
    if paper.addresses is not None:
        paper.addresses = paper.addresses.strip()
    if paper.document_type is not None:
        paper.document_type = paper.document_type.strip()
    if paper.journal is not None:
        paper.journal = paper.journal.strip()
    if paper.agent is not None:
        paper.agent = paper.agent.strip()
        if len(paper.agent) == 0:
            paper.agent = None
    # 对发表年的类型做约束，原始数据中存在例外情况
    if isinstance(paper.publish_year, str):
        try:
            paper.publish_year = int(paper.publish_year)
        except ValueError:
            paper.publish_year = None
    elif paper.publish_year is not None and not isinstance(paper.publish_year, int):
        paper.publish_year = None


def split_zhinan_maker(zhinan: Zhinan | Type[Zhinan]):
    """该函数应用于“国际权威指南_未拆分学会”表，并不适用于别的表"""
    maker: str = zhinan.maker.replace('（', '(').replace('）', ')')
    init: bool = False
    while ')' in maker and '(' in maker:
        end_idx: int = maker.find(')')
        data_line = maker[:end_idx]
        maker = maker[end_idx + 1:]
        maker_zh: str = data_line[:data_line.find('(')].strip()
        maker_en: str = data_line[data_line.find('(') + 1:].strip()
        if not init:
            zhinan.maker_zh = maker_zh
            zhinan.maker_en = maker_en
            init = True
        else:
            zhinan.maker_zh += ';' + maker_zh
            zhinan.maker_en += ';' + maker_en


# @async_function
def insert_paper(end_tag_array, thread_idx: int, idx: int = 0, limit: int = 10000):
    """多线程插入paper"""
    global total_num, active_thread
    source_session = sessionmaker(bind=source_engine)()
    target_session = sessionmaker(bind=target_engine)()
    # 数据导入
    start_idx: int = idx
    update_idx: int = 0
    if limit <= 0:
        query = source_session.query(InternationalAuthoritativeReference).offset(idx)
    else:
        query = source_session.query(InternationalAuthoritativeReference).offset(idx).limit(limit)
    for row in query:
        before_idx: int = idx
        lock.acquire()
        total_num += 1
        lock.release()
        try:
            if idx % 100 == 0:
                if limit - (idx - before_idx) > 100:
                    logger.info(f'线程{thread_idx}正在导入第{idx}~{idx + 99}条数据，'
                                f'更新{update_idx}条数据，插入{idx - start_idx - update_idx}条数据')
                else:
                    logger.info(f'线程{thread_idx}正在导入第{idx}~{idx + limit - (idx - before_idx)}条数据，'
                                f'更新{update_idx}条数据，插入{idx - start_idx - update_idx}条数据')
                try:
                    active_thread[thread_idx] = datetime.now()
                except IndexError as _:
                    pass
                target_session.commit()
            idx += 1
            # 查询对应的ut是否已经有了
            origin_paper = target_session.query(Paper).filter_by(ut=row.UT).first()
            distinguish_authors = row.author_fen == '无法区分作者' or row.author_fen == '无地址'  # 判断是否能够区分作者信息
            # origin_paper不为None的情况也有可能是之前的数据，通过cache判断这条数据是否是本次添加的
            if cache.contains(row.UT):
                insert_author(row, row.UT, target_session, distinguish_authors)
            else:
                cache.add(row.UT)  # 如果这一批次没有加过那么增加对应的缓存
                # 如果无法区分作者则入库记录
                if distinguish_authors:
                    target_session.add(PaperAuthorIndistinguishable(
                        ut=row.UT,
                    ))
                if origin_paper is None:
                    # 新增数据
                    paper = Paper(
                        en_title=row.TI,
                        is_en=True,
                        agent=row.HOSPname,
                        publish_year=row.PY,
                        ut=row.UT,
                        pmid=row.PM,
                        keywords_plus=row.DE,
                        paper_abstract=row.AB,
                        addresses='',
                        document_type=row.DT,
                        journal=row.SO,
                    )
                    paper.doi = row.DI
                    # paper.rp_fullname = row.rp_fullname
                    # paper.rp_address = row.RP_Address
                    paper.is_high_cite = True if row.HC is None or row.HC == '' else False
                    strip_paper(paper)
                    # if row.UT.startswith('WOS:') and len(row.UT) > 5:
                    #     paper.doi = row.UT[5:]
                    paper.gmt_create = datetime.now()
                    paper.gmt_modified = datetime.now()
                    target_session.add(paper)

                    insert_rp(row, row.UT, target_session)
                    insert_other_data(row, paper, target_session)
                    insert_author(row, row.UT, target_session)
                else:
                    update_idx += 1
                    # 更新数据
                    origin_paper.en_title = row.TI
                    origin_paper.publish_year = row.PY
                    origin_paper.ut = row.UT
                    origin_paper.pmid = row.PM
                    origin_paper.agent = row.HOSPname
                    origin_paper.is_high_cite = True if row.HC is None or row.HC == '' else False
                    origin_paper.keywords_plus = row.PY
                    origin_paper.paper_abstract = row.AB
                    origin_paper.document_type = row.DT
                    origin_paper.journal = row.SO
                    # origin_paper.rp_fullname = row.rp_fullname
                    # origin_paper.rp_address = row.RP_Address
                    origin_paper.doi = row.DI
                    strip_paper(origin_paper)
                    # 删除对应的相关数据
                    for zhinan_paper_ref in target_session.query(ZhinanPaperRef).filter_by(
                            paper_ut=origin_paper.ut).all():
                        target_session.delete(zhinan_paper_ref)
                    for paper_author_ref in target_session.query(PaperAuthorRef).filter_by(
                            paper_ut=origin_paper.ut).all():
                        target_session.delete(paper_author_ref)
                    for discipline in target_session.query(PaperDiscipline).filter_by(
                            paper_ut=origin_paper.ut).all():
                        target_session.delete(discipline)
                    for paper_rp_ref in target_session.query(PaperRpRef).filter_by(
                            paper_ut=origin_paper.ut).all():
                        target_session.delete(paper_rp_ref)

                    insert_rp(row, row.UT, target_session)
                    insert_other_data(row, origin_paper, target_session)
                    insert_author(row, row.UT, target_session)
        except TypeError as e:
            logger.error(f'第{idx}条数据导入失败{e}')
            if idx == before_idx:
                idx += 1
    target_session.commit()
    lock.acquire()
    active_thread[thread_idx] = None
    end_tag_array.append(idx)
    logger.info(f'线程{thread_idx}结束，结束标记为{end_tag_array[-1]}')
    lock.release()


@async_function
def insert_zhinan(end_tag_array, thread_idx: int, idx: int = 0, limit: int = 10000):
    """多线程插入指南"""
    global total_num, active_thread
    source_session = sessionmaker(bind=source_engine)()
    target_session = sessionmaker(bind=target_engine)()
    # 数据导入
    start_idx: int = idx
    update_idx: int = 0
    if limit <= 0:
        query = source_session.query(InternationalAuthoritativeGuidelinesSplit).offset(idx)
    else:
        query = source_session.query(InternationalAuthoritativeGuidelinesSplit).offset(idx).limit(limit)
    for row in query:
        before_idx: int = idx
        lock.acquire()
        total_num += 1
        lock.release()
        try:
            if idx % 100 == 0:
                if limit - (idx - before_idx) > 100:
                    logger.info(f'线程{thread_idx}正在导入第{idx}~{idx + 99}条数据，'
                                f'更新{update_idx}条数据，插入{idx - start_idx - update_idx}条数据')
                else:
                    logger.info(f'线程{thread_idx}正在导入第{idx}~{idx + limit - (idx - before_idx)}条数据，'
                                f'更新{update_idx}条数据，插入{idx - start_idx - update_idx}条数据')
                try:
                    active_thread[thread_idx] = datetime.now()
                except IndexError as _:
                    pass
                target_session.commit()
            idx += 1
            origin_zhinan: Type[Zhinan] = target_session.query(Zhinan).filter_by(zhinan_number=row.唯一指南编号).first()
            if origin_zhinan:
                if cache.contains(row.唯一指南编号):
                    # 插入对应的制定者
                    zhinan_maker_ref: ZhinanMakerRef = ZhinanMakerRef()
                    zhinan_maker_ref.zhinan_number = origin_zhinan.zhinan_number
                    zhinan_maker_ref.maker_zh = row.制定者_中文规范
                    zhinan_maker_ref.maker_en = row.制定者_英文规范
                    zhinan_maker_ref.gmt_create = datetime.now()
                    zhinan_maker_ref.gmt_modified = datetime.now()
                    target_session.add(zhinan_maker_ref)
                else:
                    cache.add(row.唯一指南编号)
                    origin_zhinan.zhinan_en_name = row.英文名称
                    origin_zhinan.zhinan_zh_name = row.中文名称
                    origin_zhinan.maker = row.制定者
                    origin_zhinan.origin_link = row.原文链接
                    origin_zhinan.publish_date = row.发布日期
                    origin_zhinan.publish_year = row.发布年份
                    origin_zhinan.gmt_modified = datetime.now()
                    # 插入对应的学科
                    for zhinan_discipline in target_session.query(ZhinanDiscipline).filter_by(
                            zhinan_number=origin_zhinan.zhinan_number).all():
                        target_session.delete(zhinan_discipline)
                    discipline_list: list[str] = [discipline.strip() for discipline in (row.指南学科 or "").split(';')]
                    discipline_list = list(set(discipline_list))
                    for discipline in discipline_list:
                        zhinan_discipline = ZhinanDiscipline(
                            zhinan_number=origin_zhinan.zhinan_number,
                            discipline=discipline,
                            gmt_create=datetime.now(),
                            gmt_modified=datetime.now(),
                        )
                        target_session.add(zhinan_discipline)
                    # 插入对应的制定者
                    for zhinan_maker_ref in target_session.query(ZhinanMakerRef).filter_by(
                            zhinan_number=origin_zhinan.zhinan_number).all():
                        target_session.delete(zhinan_maker_ref)
                    zhinan_maker_ref: ZhinanMakerRef = ZhinanMakerRef()
                    zhinan_maker_ref.zhinan_number = origin_zhinan.zhinan_number
                    zhinan_maker_ref.maker_zh = row.制定者_中文规范
                    zhinan_maker_ref.maker_en = row.制定者_英文规范
                    zhinan_maker_ref.gmt_create = datetime.now()
                    zhinan_maker_ref.gmt_modified = datetime.now()
                    target_session.add(zhinan_maker_ref)
            else:
                cache.add(row.唯一指南编号)
                zhinan = Zhinan()
                zhinan.zhinan_number = row.唯一指南编号
                zhinan.zhinan_en_name = row.英文名称
                zhinan.zhinan_zh_name = row.中文名称
                zhinan.maker = row.制定者
                zhinan.origin_link = row.原文链接
                zhinan.publish_date = row.发布日期
                zhinan.publish_year = row.发布年份
                zhinan.gmt_create = datetime.now()
                zhinan.gmt_modified = datetime.now()
                target_session.add(zhinan)
                # 插入对应的学科
                for zhinan_discipline in target_session.query(ZhinanDiscipline).filter_by(
                        zhinan_number=zhinan.zhinan_number).all():
                    target_session.delete(zhinan_discipline)
                discipline_list: list[str] = [discipline.strip() for discipline in (row.指南学科 or "").split(';')]
                discipline_list = list(set(discipline_list))
                for discipline in discipline_list:
                    zhinan_discipline = ZhinanDiscipline(
                        zhinan_number=zhinan.zhinan_number,
                        discipline=discipline,
                        gmt_create=datetime.now(),
                        gmt_modified=datetime.now(),
                    )
                    target_session.add(zhinan_discipline)
                # 插入对应的制定者
                for zhinan_maker_ref in target_session.query(ZhinanMakerRef).filter_by(
                        zhinan_number=zhinan.zhinan_number).all():
                    target_session.delete(zhinan_maker_ref)
                zhinan_maker_ref: ZhinanMakerRef = ZhinanMakerRef()
                zhinan_maker_ref.zhinan_number = zhinan.zhinan_number
                zhinan_maker_ref.maker_zh = row.制定者_中文规范
                zhinan_maker_ref.maker_en = row.制定者_英文规范
                zhinan_maker_ref.gmt_create = datetime.now()
                zhinan_maker_ref.gmt_modified = datetime.now()
                target_session.add(zhinan_maker_ref)
        except Exception as e:
            logger.error(f'第{idx}条数据导入失败{e}')
            if idx == before_idx:
                idx += 1
    target_session.commit()
    lock.acquire()
    active_thread[thread_idx] = None
    end_tag_array.append(idx)
    logger.info(f'线程{thread_idx}结束，结束标记为{end_tag_array[-1]}')
    lock.release()


if __name__ == '__main__':
    # 建立数据库的session
    start_time = time.time()
    insert_type: str = 'paper'  # paper | zhinan
    session = sessionmaker(bind=source_engine)()
    logger.info('准备工作已完成')
    try:
        # insert_paper([], 0, 393000, 393099)
        # 并发数量，建议为10。
        batch_num: int = 10
        active_thread = [datetime.now() for _ in range(batch_num)]
        end_tag_array: list = []
        if insert_type == 'paper':
            count = session.query(InternationalAuthoritativeReference).count()
        else:
            count = session.query(InternationalAuthoritativeGuidelinesSplit).count()
        batch_size: int = count // batch_num
        logger.info(f'总数：{count}')
        # 把1~bactch_size-1遍历
        for i in range(batch_num - 1):
            logger.info(f'正在执行第{i + 1}批次数据导入，起始值为{i * batch_size}，大小为{batch_size}')
            if insert_type == 'paper':
                insert_paper(end_tag_array, i, i * batch_size, batch_size)
            else:
                insert_zhinan(end_tag_array, i, i * batch_size, batch_size)
        # 执行最后一批次，需要处理剩下的所有数据
        logger.info(f'正在执行第{batch_num}批次数据导入，起始值为{(batch_num - 1) * batch_size}，'
                    f'大小为{count - (batch_num - 1) * batch_size}')
        if insert_type == 'paper':
            insert_paper(end_tag_array, batch_num - 1, (batch_num - 1) * batch_size, -1)
        else:
            insert_zhinan(end_tag_array, batch_num - 1, (batch_num - 1) * batch_size, -1)
        while len(end_tag_array) < batch_num:
            time.sleep(5)
            # 检测线程活跃时间是否距今已超过5分钟（每个线程单批次只插入100条数据，如果等待时间过长是有问题的）
            dead_thread_num: int = 0
            for active_time in active_thread:
                if active_time is not None and active_time + timedelta(minutes=50) < datetime.now():
                    dead_thread_num += 1
            logger.info(f'当前导入总数为{total_num}，当前活跃线程数为{batch_num - len(end_tag_array)}，'
                        f'预测死亡线程数为{dead_thread_num}')
            if dead_thread_num != 0 and dead_thread_num >= batch_num - len(end_tag_array):
                logger.error('当前活跃线程数等于预测死亡线程数，程序出现bug，请及时检查对应的数据')
                break
    except Exception as e:
        logger.error(str(e))
    finally:
        end_time = time.time()
        logger.info(f'总耗时{end_time - start_time}秒')
        # 关闭连接
        logger.info('正在关闭连接')
        session.close()
        # 关闭日志
        logger.info('数据导入完成')
        logger.stop()
