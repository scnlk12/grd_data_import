import pandas as pd
import pymysql
import re


def table_exists(con, table_name):
    sql = "show tables;"
    con.execute(sql)
    tables = [con.fetchall()]
    table_list = re.findall('(\'.*?\')', str(tables))
    table_list = [re.sub("'", '', each) for each in table_list]
    if table_name in table_list:
        return 1  # 存在返回1
    else:
        return 0  # 不存在返回0


if __name__ == '__main__':
    # 读取Excel
    df = pd.read_excel('data/test.xlsx')

    # mysql连接
    connect = pymysql.connect(host="localhost",
                              user="root",
                              password="123456",
                              port=3306,  # 端口
                              database="zhinan",
                              charset='utf8')

    # 创建游标对象
    cursor = connect.cursor()

    if not table_exists(cursor, 'guideline_references'):
        print('表不存在')
        try:
            create_sql = '''
                        create table guideline_references(
                        guideNo text,
                        作者数 text,
                        作者类型OLD varchar(255),
                        作者类型 text,
                        作者 text,
                        author_fen text,
                        address_fen text,
                        作者地址   text,
                        address_location   text,
                        AU1 text,
                        RPALL   text,
                        rp_fullname text,
                        处理时间    varchar(255),
                        word_contain    text,
                        word_notcontain text,
                        表征词 text,
                        排除词 tinytext,
                        是否纳入    tinytext,
                        DATAID  int,
                        PM  text,
                        PT  varchar(100),
                        AU  mediumtext,
                        AF  longtext,
                        TI  text,
                        SO  longtext,
                        LA  varchar(100),
                        DT  varchar(500),
                        DE  text,
                        ID  text,
                        AB  text,
                        AB_CN   text,
                        AB_qie  text,
                        C1  mediumtext,
                        所有作者地址  mediumtext,
                        RP  text,
                        EM  text,
                        CR  longtext,
                        NR  varchar(100),
                        QW  int,
                        Z9  varchar(100),
                        PU  text,
                        PI  text,
                        PA  text,
                        SN  varchar(100),
                        J9  varchar(100),
                        JI  varchar(100),
                        PD  varchar(100),
                        PY  varchar(50),
                        VL  varchar(50),
                        IS1 varchar(50),
                        BP  varchar(50),
                        EP  varchar(50),
                        DI  text,
                        PG  varchar(50),
                        WC  text,
                        SC  varchar(500),
                        GA varchar(500),
                        UT  varchar(255),
                        CA  text,
                        PN varchar(500),
                        SU  varchar(100),
                        SI  varchar(100),
                        AR text,
                        FU  text,
                        FX  text,
                        HC  varchar(255),
                        textSetNo   text,
                        TXTname text,
                        TI_CN   text,
                        TI_CN_KW    text,
                        DE_CN   text,
                        DE_CN_KW    text,
                        C1_Address  text,
                        RP_Address  text,
                        C1_dept text,
                        RP_dept text,
                        C1_author   varchar(255),
                        RP_author   varchar(255),
                        HospID  int,
                        HOSPname    text,
                        cn_name text,
                        IF_float    float,
                        isHOSP  int,
                        Fenqu   int,
                        DeptNAME    tinytext,
                        clgb_code_dept_old  tinytext,
                        clgb_name_dept_old  tinytext,
                        gb_code_content_old tinytext,
                        gb_name_content_old tinytext,
                        gb_code_old tinytext,
                        gb_name_old tinytext,
                        rpgb_code_dept_old  tinytext,
                        rpgb_name_dept_old  tinytext,
                        hospaddress_c1  text,
                        hospaddress_rp  text,
                        hospaddress_c1_other    text,
                        hospaddress_rp_other    text,
                        chexiao int,
                        leixing varchar(255),
                        ispipei int,
                        ishosppipei int,
                        istcm   int,
                        clgb_code_dept  varchar(255),
                        cldb_name_dept  varchar(255),
                        rpdb_code_dept  varchar(255),
                        科室  varchar(255),
                        指南编号    longtext,
                        指南编号old longtext,
                        指南中文名称  longtext,
                        指南英文名称  longtext,
                        指南制定者   longtext,
                        指南编号_去重 text,
                        gb_name text,
                        gb_codeold  text,
                        gb_nameold  text,
                        gb_name_content text,
                        gb_code_content text,
                        gb_code_zhuankeHosp text,
                        gb_name_zhuankeHosp text,
                        city    varchar(255),
                        unique_char varchar(255),
                        TI_CN_DE_CN_AB_CN   longtext,
                        TI_CNandDE_CN   longtext,
                        国际指南ut号 varchar(255),
                        NewDATAID   bigint,
                        单位署名    varchar(255),
                        isESI_HighCited int,
                        isfack  int,
                        impactfactor    varchar(255),
                        gbcodeEuqalsgbname  tinytext
                        )
                    '''
            cursor.execute(create_sql)
            connect.commit()
            print('创建成功')
        except pymysql.Error as e:
            print('创建失败')
            print(e.args[0], e.args[1])
            connect.rollback()

            # 获取行号的索引，并对其进行遍历：
    columns = df.shape[1]
    for i in df.index.values:
        # 根据i来获取每一行指定的数据
        # v1 = df.iloc[i, 0]
        # v2 = df.iloc[i, 1]
        # v3 = df.iloc[i, 2]
        # v4 = df.iloc[i, 3]
        # v5 = df.iloc[i, 4]
        # v6 = df.iloc[i, 5]
        valStr = str(df.iloc[i, 0])
        for j in range(1, columns):
            valStr += ","
            valStr += str(df.iloc[i, j])


        # SQL 插入语句
        sql = "INSERT INTO guideline_references VALUES ('" + valStr + "');"
        print(sql)
        try:
            cursor.execute(sql)
            # 提交到数据库执行
            connect.commit()
            print('数据导入成功')
        except pymysql.Error as e:
            print('数据导入失败')
            print(e.args[0], e.args[1])
            # 发生错误时回滚
            connect.rollback()
