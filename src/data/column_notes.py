"""字段中文说明补充表（人工维护）。

作用：DDL 里没写 -- 注释的新增字段（QCC 接入后、生存分析表、建模宽表等），
在此集中登记，供 export_data_dictionary.py 合并进数据字典。

维护约定：新增字段时优先写在 schema.sql 的 -- 注释里；只有补历史欠账才写这里。
键为字段名，值为中文说明；COMMON 适用于所有同名通用字段。
"""

# 跨表通用字段
COMMON = {
    "enterprise_id": "企业代理键 ENT+md5(规范化名)，FK → dim_enterprise",
    "stat_year": "统计年度（按自然年切片）",
    "cohort_year": "队列年（资质首次认定年份）",
    "computed_at": "特征计算时间戳",
    "created_at": "行创建时间",
    "updated_at": "最后一次更新时间",
    "built_at": "该表构建时间",
    "source_id": "FK → meta_data_source，数据源登记",
    "raw_id": "FK → ODS 原始行，血缘回溯用",
    "notice_id": "FK → ods_qual_notice，公示批次",
    "row_id": "ODS 原始行自增 ID",
    "region_code": "行政区划代码（GB/T 2260）",
    "region_name": "行政区划名称",
    "label_task": "标签任务：qual_survival=资质存续（主任务）/ msme_default=MSME 违约（对照）",
    "file_path": "原始文件落盘路径",
    "file_sha256": "原始文件 SHA256，复现校验用",
    "name_display": "企业显示名（可读性用，不入模）",
    "dataset_ver": "数据集版本号（口径变更必须升版，保证实验可复现）",
}

# 表专属字段
TABLE_NOTES = {
    "ads_feature_asof": {
        "as_of_policy": "特征取值时点口径（期初无后视，如 t0 / t_minus_1）",
        "feature_name": "特征名（对应宽表列名）",
        "is_available": "该时点该特征是否有值（1/0），显式标记缺失而非留 NULL",
    },
    "ads_graph_node": {
        "node_type": "节点类型 5 类：enterprise（企业）/ patent（专利）/ ipc（分类号）/ inventor（发明人）/ investor（投资机构）",
        "node_id": (
            "节点 ID，各类型口径不同："
            "enterprise = `ENT`+12 位大写 hex（同 dim_enterprise.enterprise_id）；"
            "patent = fact_patent.patent_id（中国专利为 CN 开头公开号，另有 4 件 JP/TW 公开号，"
            "为真实国外同族专利，非脏值）；"
            "ipc = IPC 分类号（部+大类+小类+大组/小组，已剥 WIPO 版本号后缀如 (2006.01)；"
            "另有 5 个节点仅到小类 A61B/A61K/A61P/C07D/C07K，源串截断无法恢复，保留原样）；"
            "inventor = `INV`+10 位 hex（同 dim_inventor.inventor_id）；"
            "investor = `IVS`+10 位 hex（源数据无机构主键，由规范化机构名 md5 派生）"
        ),
        "display_name": "展示名（企业名 / 专利标题 / IPC 小类标题 / 发明人姓名 / 投资机构名）",
    },
    "ads_graph_edge": {
        "src_type": "起点节点类型（枚举同 ads_graph_node.node_type）",
        "src_id": "起点节点 ID（格式见 ads_graph_node.node_id）",
        "dst_type": "终点节点类型（枚举同 ads_graph_node.node_type）",
        "dst_id": "终点节点 ID（格式见 ads_graph_node.node_id）",
        "edge_type": (
            "边语义。CHECK 保留 8 个枚举位，本轮实际产出 5 类："
            "files_patent（企业→专利，weight=匹配置信度）/ "
            "belongs_ipc（专利→IPC，weight=1.0 主分类、0.5 副分类）/ "
            "invented_by（专利→发明人，weight=1.0 第一发明人、0.5 其他）/ "
            "funded_by（企业→投资机构，weight=1.0）/ "
            "tech_similar（企业↔企业，weight=IPC 小类 TF-IDF 余弦，每企业 top-20、≥0.05）。"
            "未产出：co_inventor / cites / qualifies（缺源数据或由 invented_by 覆盖）"
        ),
        "time_slice": "时间切片。当前全表为 0 = 全期累计；年度切片不物化，按 app_year<=T 自建",
        "weight": "边权（0~1，语义随 edge_type 变化，见 edge_type 说明）",
    },
    "ads_graph_node_ts": {
        "node_type": "节点类型（同 ads_graph_node.node_type 的 5 类枚举：enterprise/patent/ipc/inventor/investor）",
        "node_id": "节点 ID（格式见 ads_graph_node.node_id）",
        "time_slice": "年度时间切片（1992–2026，29 个取值）；节点按「建元年」归入首现年",
        "display_name": "展示名（同 ads_graph_node.display_name）",
        "year_source": "年份溯源标记：patent_app_year（专利申请年）/ edge_min_year（由关联边推最早年）/ establish_year（成立年兜底）/ global_snapshot（全期快照 -1）/ funding_event_year（融资事件年）",
    },
    "ads_graph_edge_ts": {
        "src_type": "起点节点类型（枚举同 ads_graph_node.node_type）",
        "src_id": "起点节点 ID（格式见 ads_graph_node.node_id）",
        "dst_type": "终点节点类型（枚举同 ads_graph_node.node_type）",
        "dst_id": "终点节点 ID（格式见 ads_graph_node.node_id）",
        "edge_type": "边语义（同 ads_graph_edge.edge_type 的 5 类；tech_similar 标 global_snapshot 全期相似度快照，其余四类均按时点年份时序化）",
        "time_slice": "年度时间切片（1992–2026），边按其时点年份归入对应年",
        "weight": "边权（0~1，语义同 ads_graph_edge.weight）",
        "year_source": "年份溯源标记（global_snapshot=全期相似度快照；其余=专利申请年 / 融资事件年等）",
    },
    "ads_label": {
        "label_value": "标签值：1=观察窗内未通过复核（正类）/ 0=通过或续存",
        "observation_start": "观察窗起点（首次认定年）",
        "observation_end": "观察窗终点（到期年）",
        "n_events": "观察窗内相关事件数",
        "note": "备注：口径说明与人工审计结论",
    },
    "ads_model_dataset": {
        "name_display": "企业显示名（训练集可读性用，不入模）",
        "label": "目标标签（ads_label.label_value 快照）",
        "split": "冻结切分 train/valid/test，按企业冻结防泄漏",
    },
    "ads_survival_period": {
        "event": "结局事件：1=本期发生「未通过复核」；0=续存或右删失",
    },
    "ext_msme_sample": {
        "sample_id": "对照样本行号（1–1707）",
    },
    "bridge_patent_inventor": {
        "patent_id": "FK → fact_patent",
        "inventor_id": "FK → dim_inventor",
        "seq": "发明人署名顺序（1 开始）",
        "is_first": "是否第一发明人（1/0）",
    },
    "bridge_patent_ipc": {
        "patent_id": "FK → fact_patent",
        "ipc_code": "完整 IPC 分类号",
        "ipc_subclass": "IPC 小类（前 4 位，如 H01M）",
        "is_main": "是否主分类号（1/0）",
        "seq": "分类号在专利上的顺序",
    },
    "dim_enterprise": {
        "enterprise_type": "企业类型（工商登记类型）",
        "last_qual_year": "最近一次资质认定年份",
        "is_listed": "是否上市（1/0，本库仅 2 家为 1）",
        "has_website": "是否有官网（1/0）",
        "has_wiki": "是否有百科词条（1/0）",
        "has_thirdparty_page": "是否有第三方工商页（1/0）",
    },
    "dim_enterprise_alias": {
        "alias_id": "别名自增主键",
        "alias_name": "别名原文（曾用名 / 专利申请人变体）",
        "alias_norm": "规范化别名（去括号空格与组织形式后缀，匹配用）",
        "confidence": "匹配置信度：人工确认=1.0，规则推导 0.6–0.9",
    },
    "dim_inventor": {
        "name_display": "发明人姓名原文",
        "name_norm": "规范化姓名（同名消歧用）",
        "first_year": "首次出现年份",
        "last_year": "最后出现年份",
        "patent_cnt": "关联专利数",
    },
    "dim_ipc": {
        "parent_code": "上级 IPC 编码（层级归属）",
        "title": "IPC 分类标题",
    },
    "dim_qual_type": {
        "issuer": "认定 / 颁发机构",
        "note": "备注（层级说明等）",
    },
    "dws_tech_feature": {
        "rd_intensity_flag": "研发强度口径标注（实测 / 代理 / 缺失）",
        "n_patent_app": "当年专利申请数",
        "n_patent_grant": "当年专利授权数",
        "n_patent_invention": "当年发明专利数",
        "n_patent_utility": "当年实用新型数",
        "n_patent_design": "当年外观设计数",
        "n_patent_cited": "被引专利数（原始计数，稀疏需对数化）｜引文库未接入，设计性 NULL",
        "n_inventor": "当年去重发明人数",
        "n_ipc_subclass": "当年覆盖的 IPC 小类数",
        "first_app_year": "首个专利申请年份（企业技术起点）",
    },
    "dws_growth_feature": {
        "m_funding": "里程碑：融资事件（0/1）",
        "m_team": "里程碑：核心团队变动（0/1）",
        "m_cert": "里程碑：资质晋级（0/1，名单差分直接产出）",
        "m_cite": "里程碑：高影响力引用（0/1）",
        "rev_cagr_flag": "营收 CAGR 口径标注（实测 / 代理 / 缺失）",
        "ever_fail_review": "是否曾复核未通过（0/1）；理想设计枚举字段，本地无撤销/复核未通过公告，当前未接入且全空，不得当作实际标签使用",
        "funding_occurred": "观察期内是否发生融资（0/1）",
    },
    "fact_funding_event": {
        "source_id": "行级数据源标识：`zj_500family`（506/506 有值，A7 回填）；与 meta_data_source / meta_ingest_log 同源，属血缘列不是业务特征，勿入模",
        "event_id": "事件自增主键",
        "event_date": "事件发生日期",
        "event_year": "事件发生年份",
        "event_type": "事件类型（定增 / 融资轮次 / 股权变更）",
        "is_public_co": "事件主体是否上市公司（1/0）；非上市企业融资事件同样在表内，0 不代表数据缺失",
    },
    "fact_patent": {
        "app_no": "专利申请号",
        "title": "专利名称（100% 覆盖，可替代摘要做文本特征）",
        "app_date": "申请日",
        "pub_date": "公开日（覆盖率 94.5%）",
        "grant_date": "授权公告日（外部源缺失，用 is_granted + grant_year 替代）",
        "grant_year": "授权年份",
        "patent_type": "专利类型：发明 / 实用新型 / 外观设计",
        "abstract": "摘要原文（覆盖 2.82%，不足以做文本建模，仅作留档）",
        "n_claims": "权利要求数｜数据源未采集（0%），设计性 NULL，禁止回填",
        "family_size": "同族规模｜数据源未采集（0%），设计性 NULL，禁止回填",
        "n_cite_fwd": "前向被引数｜依赖引文库，设计性 NULL",
        "n_cite_bwd": "后向引用数｜依赖引文库，设计性 NULL",
        "is_granted": "是否已授权（1/0，覆盖率 100%）",
        "country_code": "受理国别",
        "enterprise_id": "匹配到的企业（未匹配为 NULL，血缘见 log_match）",
        "assignee_raw": "原始申请人字符串（未规范化）",
        "assignee_addr_raw": "申请人地址原文",
        "match_confidence": "名称匹配置信度",
        "match_method": "匹配方法：exact / alias / normalized / fuzzy",
    },
    "fact_patent_citation": {
        "citing_ent_id": "施引专利所属企业",
        "cited_ent_id": "被引专利所属企业",
        "cite_year": "引用发生年份",
    },
    "fact_qualification": {
        "qual_id": "资质记录自增主键",
        "qual_type": "资质类型，FK → dim_qual_type",
        "batch_no": "公示批次号",
        "publish_date": "名单公示日期",
        "status": "状态：有效 / 失效",
    },
    "fact_qualification_event": {
        "event_id": "事件自增主键",
        "event_date": "事件发生日期",
        "event_year": "事件发生年份",
        "event_type": "事件类型：upgrade / downgrade / expire / renew",
        "from_qual": "变更前资质层级",
        "to_qual": "变更后资质层级",
        "evidence_qual_id": "证据记录，FK → fact_qualification",
        "note": "事件备注",
    },
    "log_match": {
        "match_id": "匹配审计自增主键",
        "stage": "所处阶段：fetch / parse / match / build",
        "patent_id": "匹配到的专利",
        "raw_name": "待匹配的原始名称",
        "candidate_ent": "候选企业 ID",
        "method": "匹配方法",
        "score": "匹配得分（0–1）",
        "decision": "决策：auto / manual_accept / manual_reject",
        "reviewed_by": "人工复核人",
        "reviewed_at": "人工复核时间",
    },
    "meta_data_source": {
        "source_name": "数据源名称",
        "source_type": "源类型：official_list / patent_db / open_dataset / market_api / internal / manual",
        "url": "源地址",
        "fetch_mode": "获取方式：api / bulk_download / web_parse / manual / none",
        "first_fetch": "首次获取时间",
        "last_fetch": "最近获取时间",
        "is_active": "是否启用（1/0）",
    },
    "meta_ingest_log": {
        "log_id": "日志自增主键",
        "stage": "阶段：fetch / parse / match / build",
        "target_table": "写入的目标表",
        "rows_in": "读入行数",
        "rows_ok": "成功行数",
        "rows_bad": "失败行数",
        "started_at": "开始时间",
        "finished_at": "结束时间",
        "status": "状态：ok / partial / failed",
        "message": "说明与错误信息",
    },
    "ods_patent_raw": {
        "title": "专利名称原文",
        "abstract": "摘要原文（上游仅少量提供）",
        "app_date": "申请日原文",
        "pub_date": "公开日原文",
        "grant_date": "授权日原文",
        "inventor_raw": "发明人原始字符串（可能多人拼接）",
        "ipc_raw": "IPC 原始字符串（可能多个分类号）",
        "legal_status_raw": "法律状态原文（如：授权 / 未缴年费专利权终止）",
        "country_code": "受理国别",
        "row_no": "在原始文件中的行号",
        "ingested_at": "入库时间",
    },
    "ods_qual_notice": {
        "notice_id": "公示批次自增主键",
        "qual_type": "本批次资质类型",
        "publish_date": "公示发布日期",
        "source_url": "名单原文 URL",
        "fetched_at": "抓取时间",
    },
    "ods_qual_company_raw": {
        "ingested_at": "入库时间",
    },
    "dws_fusion_feature": {},
    "ads_feature_asof2": {},
}

# 建模宽表复用的特征说明（与 dws 同名同义）
FEATURE_NOTES = {
    "inv_patent_ratio": "发明专利申请量 / 专利申请总量",
    "grant_rate": "按申请年对齐的授权率（剔除未决项）",
    "patent_citation": "近 5 年被引总数｜引文库未接入，设计性 NULL（非漏填）",
    "tech_breadth_ipc_class": "IPC 小类覆盖数（技术广度·计数口径）",
    "tech_breadth_entropy": "IPC 分布 Shannon 熵（技术广度·熵口径）",
    "patent_triple_score": "专利三值评分（SciBERT+被引/同族/权利要求）｜四源全缺，设计性 NULL，见 outputs/field_gap_registry.md",
    "core_staff_stability": "核心人员稳定性 = 1 − 年流失率",
    "rd_intensity": "研发强度（替代口径=研发人员占比）",
    "rev_cagr": "3 年营收 CAGR",
    "emp_cagr": "3 年员工数 CAGR",
    "patent_cagr": "3 年专利申请 CAGR",
    "funding_to_last_val": "本轮融资额 / 上轮投后估值（非上市用资质晋级代理）",
    "investor_prestige": "投资机构知名度等级",
    "qual_rank": "资质层级（科技型→高新→专精特新→小巨人）",
    "qual_rank_delta": "资质层级年度变化",
    "qual_upgrade_cum": "累计晋级次数",
    "tech_conversion": "技术转化效率 = 营收 CAGR / 专利 CAGR",
    "cap_tech_synergy": "资本-技术协同（融资后专利产出提速，P2 暂不做）",
    "tech_growth_inter": "技术 × 成长交互项",
    "n_patent_collab": "合作申请专利数（申请人为多家）",
    **{k: v for k, v in TABLE_NOTES.get("dws_tech_feature", {}).items()},
    **{k: v for k, v in TABLE_NOTES.get("dws_growth_feature", {}).items()},
    # ---- v3.1 窗口技术特征（cohort 认定时点口径，2026-12-17 落库）----
    # 源：3000家_IPC特征_窗口版_含发明占比授权率.csv / 3000家_技术特征.csv /
    #     3000家_窗口内专利特征.csv / 3000家_数据整合总表.xlsx（名称与库 100% 直匹）
    # 同时供 ads_model_dataset 8 个 _w 列、ods_window_tech_feature_3000 贴源列、
    # v_model_dataset_flat 视图列取说明（note_for / view_note_for 的特征复用层）
    "as_of_year": "观测截止年；窗口口径为 cohort 认定时点，与 due_minus_1（到期前一年）不同",
    "n_ipc_subclass_w": "窗口内 IPC 小类数（cohort 口径）；全量覆盖 3000/3000",
    "tech_breadth_entropy_w": "窗口内 IPC 小类香农熵（cohort 口径）；覆盖 2856/3000",
    "n_ipc_section_w": "窗口内 IPC 部数（cohort 口径）；全量覆盖",
    "n_ipc_maingroup_w": "窗口内 IPC 大组数（cohort 口径）；全量覆盖",
    "ipc_query_patent_count": "IPC 特征查询命中的专利数（cohort 窗口口径）",
    "n_inventor_w": "窗口内去重发明人数（cohort 口径）；覆盖 2878/3000",
    "n_grant_window": "窗口内授权专利数（cohort 口径）",
    "tech_conversion_w": "窗口内技术转化率（授权/申请，cohort 口径）",
    "core_staff_stability_w": "窗口内核心人员稳定性（1−近3年均值流失率，cohort 口径）；覆盖 2246/3000",
    "staff_churn_3y_avg": "近 3 年人员流失率均值（cohort 口径）；覆盖 2246/3000",
    "churn_years": "流失率计算实际用到的年数（不足 3 年按实有年数）",
    "patent_window_count": "窗口内专利数（截至 cohort 认定时点，企查查口径）；全量覆盖",
    "patent_window_invention": "窗口内发明专利数（cohort 口径）",
    "patent_window_invention_ratio": "窗口内发明专利占比（cohort 口径）",
    "patent_window_grant": "窗口内授权专利数（cohort 口径）",
    "patent_window_grant_rate": "窗口内专利授权率（cohort 口径）",
    "qcc_patent_count": "企查查口径专利总数（全期，用于与窗口值对照）",
    "src_ipc": "贴源追溯：IPC 特征来源文件名",
    "src_tech": "贴源追溯：技术特征来源文件名",
    "src_pat": "贴源追溯：窗口专利特征来源文件名",
}


def note_for(table: str, column: str) -> str:
    """按 表专属 → 特征复用 → 通用 的顺序取说明。"""
    return (TABLE_NOTES.get(table, {}).get(column)
            or FEATURE_NOTES.get(column)
            or COMMON.get(column)
            or "")


# DDL 表注释缺失时的补充（DDL 里只有分隔线的情况）
TABLE_COMMENTS = {
    "ads_feature_asof": "时点特征长表：企业 × 时点 × 特征（严格无后视口径，建模主数据源）",
    "ads_survival_period": "生存分析 person-period 长表：企业 × 期次（含结局事件，替代静态口径）",
    "ods_qcc_annual": "企查查工商年报原始落地（企业 × 年报年度）。财务快照的来源表，"
                      "实测只有 2025 单年，故 rev_cagr / emp_cagr 无 ≥2 年序列可算",
    "ods_qcc_cert": "企查查资质证书原始落地（一行一张证书）。"
                    "与 CNIPA 名单口径不同：这里是企业自持证书，资质层级特征取自名单而非本表",
    "ods_qcc_shareholder": "企查查股东原始落地（一行一个股东）。"
                           "用于股权结构与企业关系归集，不参与资质存续标签构造",
    "ads_graph_node_ts": "时序图节点年度切片：5 类实体（企业/专利/IPC/发明人/投资机构）"
                         "按建元年归入 1992–2026 共 29 个时间切片，节点时序化率 100%，year_source 可溯源",
    "ads_graph_edge_ts": "时序图边年度切片：四类关系边（invented_by/belongs_ipc/files_patent/funded_by）"
                         "按时点年份时序化、tech_similar 标 global_snapshot 全期快照，边时序化率 94.9%",
    "ods_window_tech_feature_3000": (
        "v3.0 窗口技术特征原始落地（2026-12-17）：三源并排一行一企业，"
        "时点口径 = cohort（认定年），与 asof cohort 视图 1675/1675 吻合。"
        "IPC 5 列 + 发明人数 + 窗口专利 5 列 + 人员稳定性/流失率，"
        "来源 3000家_IPC特征_窗口版_含发明占比授权率.csv / 3000家_技术特征.csv / "
        "3000家_窗口内专利特征.csv（名称与库 100% 直匹）。"
        "宽表 8 个窗口列由本表派生；v3.1 起不写 ads_feature_asof 长表"
        "（避免把 cohort 锚点从 1675 扩到 3000，破坏 3350 锚点 as-of 契约）"
    ),
    "ods_integrated_master_20261224": (
        "v3.2 数据侧整合总表贴源落地（2026-12-24）：s109 由 11 个来源文件按企业名称拼成，"
        "214 个中文列原样保留 + enterprise_id 关联键，3000 行 / 名称与库 100% 直匹。"
        "涵盖主表 121 列、500 专属重算 33、工商变更融资 18、行政处罚 4、"
        "CC 引用文献 5、IPC 窗口 5、成长轨迹 13、窗口内专利 5、A股 5 家 CAGR 5、标签 4；"
        "列级口径见同名 xlsx 的「字段说明」sheet。纯新增贴源表，"
        "不修改 ads_model_dataset / ads_feature_asof / ads_label / 任何视图"
    ),
}


def table_comment(table: str, ddl_comment: str) -> str:
    """人工补充优先（DDL 里注释位置不规范时，自动提取会抓到块内说明行）。"""
    return TABLE_COMMENTS.get(table) or ddl_comment


# ---------------- 视图 ----------------
# 视图没有 DDL 行内注释可解析，全部人工登记；同名特征列走 FEATURE_NOTES / COMMON 兜底。
VIEW_COMMENTS = {
    "v_asof_feature_coverage": "时点特征覆盖度（企业 × 口径 × 特征），判断某特征能不能进时点模型",
    "v_data_coverage": "数据覆盖度体检（13 个对象的记录数一览）",
    "v_enterprise_profile": "企业画像速览：主表 + 资质履历 + 专利数一行看全（不做时点切分）",
    "v_model_dataset_asof_flat": "建模宽表 + 标签，时点口径（**无后视泄漏的主入口**）；"
                                 "614 行 = 307 家 × 2 种 as_of_policy，不是 614 家企业",
    "v_model_dataset_flat": "建模宽表 + 标签，静态口径（含后视信息，仅用于对照与复现旧结论）",
    "v_patent_canonical": "专利唯一化口径（一件专利 × 一个归属企业一行），专利级聚合的唯一入口",
    "v_patent_yearly": "年度专利产出（企业 × 年），canonical 去重后按申请年切分",
    "v_qual_history": "资质履历（企业 × 资质 × 批次时间线），成长轨迹 G1 的原料",
}

VIEW_NOTES = {
    "v_asof_feature_coverage": {
        "as_of_policy": "时点口径：cohort=认定当年 / due_minus_1=到期前一年",
        "feature_name": "特征名（对应 ads_model_dataset 列名）",
        "n_sample": "该口径下参与统计的企业-时点数（分母）",
        "n_available": "其中有值的条数（is_available=1）",
        "coverage": "覆盖率 = n_available / n_sample；低于 50% 不建议进模型",
    },
    "v_data_coverage": {
        "obj": "统计对象名（表名或指标名）",
        "n": "该对象的记录数",
    },
    "v_enterprise_profile": {
        "name_display": "企业显示名",
        "enterprise_type": "企业类型（源标注原文，不做推断）",
        "first_qual_year": "首次获得科技类资质的年份",
        "last_qual_year": "最近一次获得资质的年份",
        "max_qual_rank": "历史最高资质层级（1 科技型 → 4 小巨人）",
        "n_patent": "专利总数（走 v_patent_canonical 唯一化，非 fact_patent 行数）",
        "n_invention": "发明专利数（同上，唯一化口径）",
    },
    "v_patent_canonical": {
        "app_no": "申请号，视图唯一键（一件专利一行 × 一个归属企业）",
        "patent_id": "代表公告号：组内优先取授权公告文本",
        "n_records": "该组并入了多少条原始行（1=无重复，2=申请公布+授权公告两份文本）",
        "patent_ids": "组内全部公告号（逗号分隔，供审计追溯）",
        "title": "专利名称",
        "n_distinct_titles": "组内不同标题数（>1 说明存在更名或匹配噪声）",
        "abstract": "摘要（源仅约 2.8% 提供，缺失属源上限）",
        "app_date": "申请日",
        "app_year": "申请年，as-of 切分的时间基准",
        "pub_date_first": "组内最早公开日（通常是申请公布）",
        "pub_date_last": "组内最晚公开日（通常是授权公告）",
        "patent_type": "专利类型：invention / utility / design，决定审结期长短",
        "legal_status": "法律状态（取组内最新一条）；仅授权公告文本才有值",
        "is_granted": "**此刻是否仍在权**（不等于'是否授权过'，见字典 §6）",
        "is_granted_ever": "**是否曾经获得授权**（kind code ∈ B/U/S/C 或 is_granted=1）；授权率必须用这个",
        "grant_kind": "授权公告 kind code（B/U/S/C），未授权为 NULL",
        "ipc_main": "主分类号（源覆盖 49.3%，缺的是源上限不是漏填）",
        "match_method": "企业归属匹配方法：exact / alias / fuzzy",
        "match_confidence": "匹配置信度，fuzzy 匹配低于 0.9 建议人工抽查",
    },
    "v_patent_yearly": {
        "n_app": "当年申请量（canonical 唯一化后）",
        "n_grant": "当年授权公告量（按 grant_kind 非空计，唯一化后）",
        "n_inv": "当年发明专利申请量",
        "n_uty": "当年实用新型申请量",
        "n_des": "当年外观设计申请量",
        "n_ipc": "当年涉及的 IPC 小类数（技术广度的时间切片）",
    },
    "v_qual_history": {
        "year": "获得/公示年份",
        "qual_type": "资质类型代码",
        "qual_name": "资质名称原文",
        "level_rank": "资质层级（1 科技型 → 2 高新 → 3 专精特新 → 4 小巨人）",
        "status": "状态：有效 / 失效 / 公示中",
        "is_renewal": "是否复核换证（1=换证，0=首次认定）",
        "valid_until": "有效期截止日（资质存续标签的到期基准）",
    },
    "v_model_dataset_flat": {
        "label": "建模用标签（= ads_label.label_value；split=excluded 的行填 0 占位，不可当真）",
        "split": "数据集划分：train / val / test / excluded（excluded = 观察窗未结束的假续存样本）",
        "split_protocol": "划分协议说明（按企业分组，避免同企业跨集泄漏）",
        "label_name": "标签中文名（论文用）",
        "label_value": "标签原值：1=观察窗内未通过复核，0=通过或续存",
    },
}

VIEW_NOTES["v_model_dataset_asof_flat"] = {
    **VIEW_NOTES["v_model_dataset_flat"],
    "label": "建模用标签（= ads_label.label_value）：1=观察窗内未通过复核，0=通过或续存",
    "split": "数据集划分：train / val / test；**不含 excluded**（观察窗未结束的企业不进本视图）",
    "as_of_policy": "特征时点口径：cohort=认定当年 / due_minus_1=到期前一年；"
                    "同一企业两行，建模须按 enterprise_id 分组切分",
    "as_of_year": "特征观测截止年（含），该行所有特征只用到这一年及以前的数据",
    "m_funding": "⚠️ 本列恒 NULL（不是漏补）：v1.6 起的融资补算落在旁路表 "
                 "ads_feature_asof_funding / 视图 v_feature_asof_funding，"
                 "主宽表 29 列结构与 ASOF_VER 绑定，禁止原地 UPDATE。"
                 "要用融资特征必须 LEFT JOIN v_feature_asof_funding，"
                 "且必须按 (enterprise_id, as_of_policy) 双键连接；"
                 "单按 enterprise_id 会把 614 行撑成 1228 行伪重复",
    "investor_prestige": "⚠️ 本列恒 NULL（不是漏补）：补算值是 "
                         "investor_prestige_best / investor_prestige_latest 两式，"
                         "在 v_feature_asof_funding；接入口径同本视图 m_funding 列，"
                         "必须按 (enterprise_id, as_of_policy) 双键 LEFT JOIN",
}

# ---------------------------------------------------------------------------
# 算法端唯一训练入口：307 行 × 17 列，一行 = 一家企业
# ---------------------------------------------------------------------------
VIEW_COMMENTS["v_model_train_ready"] = (
    "**算法端唯一训练入口**：307 行 = 307 家企业 × 1 行（固定 as_of_policy='cohort'），"
    "已物理隔离 193 行 excluded 假续存样本、剔除 4 个 cohort 内常量列。"
    "**不含 v1.6 融资补算特征**：需要融资特征时按 (enterprise_id, as_of_policy) "
    "双键 LEFT JOIN v_feature_asof_funding，见 v_model_dataset_asof_flat 的列说明"
)

VIEW_NOTES["v_model_train_ready"] = {
    **VIEW_NOTES["v_model_dataset_asof_flat"],
    "enterprise_id": "企业主键（ENT + 12 位 hex），全库唯一；建模切分依据",
    "name_display": "企业显示名，仅供人工核对，**不入模**",
    "region_code": "行政区划码（330100 杭州 等）；**同时是队列分层变量，勿当普通特征**",
    "cohort_year": "队列年（= 首次高企认定年）：2021 有 160 家 / 2022 有 147 家；"
                   "2021 队列断档样本占比 5.0%，2022 为 8.8%，跨队列混训须带队列权重",
    "split": "已固定：train 214 / val 54 / test 39（企业级 md5 切分）；"
             "**禁止再按行随机切分**，否则同一企业会同时进训练与验证",
    "label": "标签（代理标签，非官方违约口径）：1=观察窗内未通过复核，0=通过或续存；"
             "全表 21 正 / 286 负（6.84%）",
    # 下列特征均为「观测截止 as_of_year 及以前」口径，无后视
    "n_patent_app": "专利申请数（canonical 去重后按申请号计）；单变量 AUC 0.3905（负相关）",
    "n_patent_invention": "发明专利申请数；单变量 AUC 0.5102（无判别力）",
    "n_patent_grant": "专利授权数；单变量 AUC 0.2788（强负相关，最有用之一）",
    "inv_patent_ratio": "发明专利占比；单变量 AUC 0.6185（正相关，最强正信号）",
    "tech_conversion": "技术转化率（曾授权 / 申请）；单变量 AUC 0.2956（强负相关）",
    "n_ipc_subclass": "IPC 小类数（技术领域广度）；单变量 AUC 0.4868（无判别力）",
    "tech_breadth_entropy": "IPC 分布香农熵；单变量 AUC 0.4817（无判别力）",
    "tech_breadth_ipc_class": "IPC 大类数；单变量 AUC 0.4868（无判别力）",
    "n_inventor": "发明人数；单变量 AUC 0.3825（负相关）",
    "grant_rate": "as-of 授权率（曾授权 + 审结期过滤）；单变量 AUC 0.5185（无判别力）。"
                  "⚠️ 2021 队列 160 家**全为 1.0**，跨队列混训会退化成队列哑变量，建议优先剔除",
    "core_staff_stability": "核心人员稳定性；覆盖率仅 78.2%，单变量 AUC 0.5227（无判别力）",
    # ---- v3.0 窗口技术特征（cohort 认定时点口径，2026-12-17 落库）----
    # 源：3000家_IPC特征_窗口版_含发明占比授权率.csv 等 3 份（名称 100% 匹配）
    "n_ipc_subclass_w": "窗口内 IPC 小类数（cohort 认定时点口径）；全量覆盖 3000/3000",
    "tech_breadth_entropy_w": "窗口内 IPC 小类香农熵（cohort 口径）；覆盖 2856/3000",
    "n_ipc_section_w": "窗口内 IPC 部数（cohort 口径）；全量覆盖",
    "n_ipc_maingroup_w": "窗口内 IPC 大组数（cohort 口径）；全量覆盖",
    "n_inventor_w": "窗口内去重发明人数（cohort 口径，源 3000家_技术特征.csv）；覆盖 2878/3000",
    "core_staff_stability_w": "窗口内核心人员稳定性（1−近3年均值流失率，cohort 口径）；覆盖 2246/3000",
    "staff_churn_3y_avg": "近 3 年人员流失率均值（cohort 口径）；覆盖 2246/3000",
    "patent_window_count": "窗口内专利数（cohort 认定时点为止，源企查查口径）；全量覆盖",
}


# ---------------------------------------------------------------------------
# v1.4 口径诊断视图（依据数据交付包评审报告 XM-2026-RPT-001）
# 它们不替换任何既有视图，只用来回答「这个数到底该信哪个」。
# ---------------------------------------------------------------------------
VIEW_COMMENTS["v_patent_master"] = (
    "**专利唯一对外口径**：一行 = 一个申请号（30,103 行）。"
    "对外报「专利件数」一律 COUNT(*) 本视图；fact_patent 是 32,969 行（A/B 两份文本各一行），"
    "v_patent_canonical 是 30,346 行（一件专利 × 一个归属企业）"
)
VIEW_NOTES["v_patent_master"] = {
    "app_no": "申请号，本视图唯一键（一件专利一行，不再按企业拆行）",
    "patent_id_repr": "代表公告号：组内最小公告号，仅作追溯用",
    "enterprise_id": "归属企业（多个归属时取任一家，具体见 join_status=multi_assignee）",
    "n_enterprise": "该申请号归属几家企业（1=唯一，>1=同族跨企业申报）",
    "join_status": "matched=已匹配单一企业 / multi_assignee=同一申请号归属多家企业 / "
                   "unmatched=未匹配进 500 户清单",
    "title": "专利名称",
    "abstract": "摘要（源仅约 851 个申请号提供，缺失属源上限，不可回填）",
    "has_abstract": "1=该申请号有摘要（851 个）/ 0=无",
    "app_date": "申请日",
    "app_year": "申请年，年度切片与 as-of 切分的时间基准",
    "is_granted_ever": "**曾授权**（≠ 当前在权；算授权率必须用这一列）",
    "grant_kind": "授权公告的 kind code（B/U/S/C），无授权则为 NULL",
    "patent_type": "专利类型：invention / utility / design",
    "ipc_main": "主 IPC 分类号",
    "n_records": "该申请号在 fact_patent 里并入的原始行数（1 或 2）",
}

VIEW_COMMENTS["v_label_mechanism"] = (
    "标签机制台账：n_events × cohort 的断档样本分布。"
    "**用来钉住一个事实：n_events=1 的 21 家 100% 断档样本、n_events>=2 的 286 家 0% 断档样本，"
    "标签≈「是否只被认定过一次」** —— n_events 绝不可进特征"
)
VIEW_NOTES["v_label_mechanism"] = {
    "n_events": "资质认定次数（1 次 → 全为断档样本；>=2 次 → 全为续存样本）",
    "cohort_year": "队列年（首次认定年）",
    "n_enterprise": "该组企业数",
    "n_positive": "该组断档样本数",
    "n_negative": "该组续存样本数",
    "positive_rate": "断档样本占比；本表的设计用途就是让「完全分离」一眼可见",
}

VIEW_COMMENTS["v_model_train_ready_cv"] = (
    "**交叉验证推荐口径**：在 v_model_train_ready 基础上加 fold_id（5 折、按 label 分层、"
    "企业不跨折，每折断档样本 4~5 个）。原 split 的 val 只有 2 个断档样本，早停/阈值不可靠"
)
VIEW_NOTES["v_model_train_ready_cv"] = {
    **VIEW_NOTES["v_model_train_ready"],
    "fold_id": "1..5，按 label 分层后轮转分配；每折断档样本 >= 4，企业不跨折。"
               "只做 CV 不做独立测试集时用它，不要再用 split",
}

VIEW_COMMENTS["v_feature_missing_reason"] = (
    "特征缺失原因（仅列 is_available=0 的行）：把「缺多少」升级为「为什么缺」，"
    "避免把「源没接入」和「该企业确实没有」混为一谈"
)
VIEW_NOTES["v_feature_missing_reason"] = {
    "n_patent_observable": "按申请年且 as-of 时点已公开可观测的专利数（pub_date_last<=as_of 或为空）",
    "feature_name": "特征名（对应 ads_feature_asof.feature_name）",
    "enterprise_id": "企业主键",
    "as_of_policy": "时点口径：cohort=认定当年 / due_minus_1=到期前一年",
    "as_of_year": "特征观测截止年（含）",
    "missing_reason": "source_not_integrated=源数据未接入或经决策保持 NULL（见缺口登记册）/ "
                      "no_patent_in_window=观察窗 2019..as_of 内无专利 / "
                      "insufficient_sample=其他原料不足（如授权未过审结期）",
    "n_patent_by_appyear": "申请年 <= as_of 的专利数（不看公开日）",
    "n_patent_in_window": "观察窗 2019..as_of 内的专利数（ETL 实际使用的口径）",
}

VIEW_COMMENTS["v_graph_coverage"] = (
    "图谱覆盖体检：每家企业各类边数一行看全，替代人工 COUNT（评审 §5.1 的复算入口）"
)
VIEW_NOTES["v_graph_coverage"] = {
    "enterprise_id": "企业主键",
    "name_display": "企业显示名",
    "n_patent_edge": "files_patent 出边数（= 匹配到该企业的专利件数）",
    "n_ipc_subclass": "该企业专利覆盖的 IPC 小类数",
    "n_inventor": "该企业专利涉及的发明人数（v1.4 起已入图）",
    "n_tech_similar": "tech_similar 边数（只算 top-20 邻居，无向边计一次）",
    "n_investor": "funded_by 出边数（投资机构数，v1.4 起已入图）",
}

VIEW_COMMENTS["v_graph_patent_timeline"] = (
    "年度切片规模台账：给算法端按 T 自建时序图用（口径 app_year <= T）。"
    "预置图仍是全期单切片（time_slice=0），本视图只回答「每个 T 有多少料」"
)
VIEW_NOTES["v_graph_patent_timeline"] = {
    "time_slice": "切片年 T（= 专利申请年上限）",
    "n_patent": "该年新增申请号数",
    "n_patent_matched": "该年新增且已匹配企业的申请号数",
    "n_enterprise": "该年有专利申请的企业数（当年口径，非累计）",
    "n_patent_cum": "截至 T 的累计申请号数（= T 切片图的节点规模）",
    "n_patent_matched_cum": "截至 T 的累计已匹配申请号数（= T 切片 files_patent 边规模）",
}

VIEW_COMMENTS["v_train_ready_window_fixed"] = (
    "等长观察窗复算表：把两个队列统一压到 as_of 前 3 年再比。"
    "**队列专利数差异约有一半来自窗口长度（2021 只有 3 年、2022 有 4 年），不是技术能力**"
)
VIEW_NOTES["v_train_ready_window_fixed"] = {
    "enterprise_id": "企业主键",
    "cohort_year": "队列年",
    "label": "标签（同 v_model_train_ready）",
    "n_patent_3y": "cohort_year-2 .. cohort_year 三年内的申请号数（等长口径）",
    "n_invention_3y": "同三年内的发明申请数",
    "n_patent_window": "2019 .. cohort_year 的申请号数（= ETL 原口径，队列间不等长）",
    "inv_patent_ratio_3y": "等长口径的发明专利占比",
}

VIEW_COMMENTS["v_feature_discrimination"] = (
    "特征判别力分队列复算（评审 §3.3 / §4.2 的落地）：一行 = 一个特征 × 一个样本范围。"
    "AUC 用 Mann-Whitney U 平均秩等价式算，与 sklearn roc_auc_score 数值一致。"
    "**全样本 AUC 会混入队列效应，引用单一特征效应前必须先看本视图的分队列值**"
)
VIEW_NOTES["v_feature_discrimination"] = {
    "cohort_scope": "样本范围：'all' = 全样本 307 家；'2021' / '2022' = 该队列单独算",
    "feature_name": "特征名（对应 v_model_train_ready 列名）",
    "n_all": "该范围内的样本企业数（含特征缺失者）",
    "n_missing": "该范围内特征为 NULL 的企业数",
    "n_valid": "实际参与 AUC 计算的企业数（= n_all − n_missing）",
    "n_pos": "参与计算的断档样本数",
    "n_neg": "参与计算的续存样本数",
    "auc": "单变量 AUC（0.5 = 无判别力；<0.5 表示数值越小越可能是断档样本）",
    "mean_pos": "断档样本均值（仅有效样本）",
    "mean_neg": "续存样本均值（仅有效样本）",
    "v_min": "该范围该特征最小值",
    "v_max": "该范围该特征最大值",
    "stability_note": "稳定性警示：断档样本 < 10 时标注「AUC 不稳，只作方向参考」",
}

TABLE_NOTES["ads_feature_asof_funding"] = {
    "enterprise_id": "企业主键；与 as_of_policy 共同构成 JOIN 双键（单独用它连接会产生伪重复）",
    "m_funding": "窗口内是否有融资事件（0/1；0=有观测无事件，与 NULL 语义不同）",
    "n_funding_events": "窗口内融资事件数（评审报告 §2.3(3)「融了几轮」的落地）",
    "investor_prestige_best": "窗口内最好机构等级（1=头部 VC … 4=个人天使；NULL=无带等级事件）",
    "investor_prestige_latest": "最近一次带等级事件的机构等级（NULL=无带等级事件）",
    "as_of_policy": "口径同 ads_feature_asof：cohort=认定前 / due_minus_1=到期前一年；"
                    "**与主宽表连接时必须同时匹配 enterprise_id 与 as_of_policy**",
    "as_of_year": "观测截止年；窗口=event_year <= as_of_year",
}

TABLE_COMMENTS["ads_feature_asof_funding"] = (
    "融资特征 as-of 补算表（v1.6）：m_funding / n_funding_events / 机构等级两式，"
    "614 行 = 307 家 × 2 口径。**这是旁路表，不回写主宽表**："
    "v_model_dataset_asof_flat 的 m_funding / investor_prestige 仍恒 NULL（设计，不是漏补），"
    "必须用 (enterprise_id, as_of_policy) 双键 LEFT JOIN v_feature_asof_funding 才能取到值；"
    "禁止原地 UPDATE 主宽表 29 列结构（ASOF_VER 升版规则）。"
    "覆盖 MNAR：cohort 60/307、due_minus_1 95/307，入模须带是否披露的指示意识"
)

VIEW_COMMENTS["v_feature_asof_funding"] = (
    "融资特征 as-of 查询视图（v1.6）：m_funding / n_funding_events / 机构等级两式。"
    "覆盖有限（cohort 口径 60/307 家），MNAR；不进 v_model_train_ready，"
    "**接入口径：SELECT d.*, f.m_funding AS m_funding_asof FROM "
    "v_model_dataset_asof_flat d LEFT JOIN v_feature_asof_funding f "
    "ON f.enterprise_id=d.enterprise_id AND f.as_of_policy=d.as_of_policy**"
    "（双键缺一不可，单键会把 614 行撑成 1228 行）"
)
VIEW_NOTES["v_feature_asof_funding"] = TABLE_NOTES["ads_feature_asof_funding"]

VIEW_COMMENTS["v_feature_cohort_gap"] = (
    "队列反差台账：把「全样本看起来有用、拆开就散架」的特征单独拎出来。"
    "|AUC₂₀₂₁ − AUC₂₀₂₂| ≥ 0.20 判为队列间不一致，此类特征的全样本 AUC 不得单独引用"
)
VIEW_NOTES["v_feature_cohort_gap"] = {
    "feature_name": "特征名",
    "n_pos_all": "全样本断档样本数（有值者）",
    "auc_all": "全样本 AUC",
    "n_pos_2021": "2021 队列断档样本数",
    "auc_2021": "2021 队列 AUC",
    "n_pos_2022": "2022 队列断档样本数",
    "auc_2022": "2022 队列 AUC",
    "auc_gap_21_22": "两队列 AUC 之差（取 2021 − 2022，正负号有意义）",
    "gap_vs_full_2021": "2021 队列偏离 0.5 的程度 − 全样本偏离 0.5 的程度",
    "gap_vs_full_2022": "2022 队列偏离 0.5 的程度 − 全样本偏离 0.5 的程度",
    "verdict": "判定：队列差距 ≥0.20 记「全样本 AUC 不可单独引用」，否则「基本一致」",
}


VIEW_COMMENTS["v_enterprise_grade_l0"] = (
    "企业「技术与资质梯队分档」L0 规则基线（v1.7，方案 §4 / §6 P0）：字典序分层 "
    "E 预警 → D 观察 → A 引领 → B 优质 → C 稳健，实测 44/95/275/83/3 家合计 500。"
    "这是可审计对照基线，不是信用好坏结论；不是 as-of 训练口径，不得入模验证；"
    "A/B 档判据用了第三方等级，禁止再用同字段反向验证（循环定义）。"
    "admin_penalty_cnt 语义与字段名不符，已排除在判据外。"
)
VIEW_NOTES["v_enterprise_grade_l0"] = {
    "enterprise_id": "企业代理键 ENT+12 位 hex；一家一行，覆盖 dim_enterprise 全部 500 家",
    "grade": "五档中文名：A 引领 / B 优质 / C 稳健 / D 观察 / E 预警（档次是输出，不是标签）",
    "grade_code": "档位单字母码 A–E，便于排序与分组聚合",
    "hit_rule": "实际命中的判据（如 E:严重失信 / D:风险负面 / A:小巨人 / C:兜底），可审计优先级",
    "serious_dishonesty_cnt": "判据输入：严重失信计数，>0 一票定 E 档（原字段 COALESCE 为 0）",
    "biz_anomaly_cnt": "判据输入：经营异常计数，>0 一票定 E 档",
    "biz_status": "判据输入：工商经营状态；非 NULL 且不等于「开业」一票定 E 档",
    "risk_negative_cnt": "判据输入：风险负面计数，>0 进 D 档（优先级低于 E）",
    "is_little_giant": "判据输入：是否小巨人；=1 且未命中 E/D 时进 A 档",
    "qcc_tech_level_ord": "判据输入：第三方技术等级序数（1–5）；>=5 进 A 档，=4 且信用等级>=11 进 B 档",
    "qcc_credit_level_ord": "判据输入：第三方信用等级序数（1–12）；仅与技术等级=4 组合判定 B 档",
    "label_value_qual_survival": "判据输入：qual_survival 弱标签；1=资质断档信号进 D 档；-1=未打标的 193 家，不参与 D 档判定，不是续存样本",
    "grade_ver": "分档规则版本 l0_v1.0；判据或口径变更必须升版，禁止跨版本比较实验结论",
    "scope_note": "使用边界声明：静态快照规则基线，非 as-of 训练口径，禁止入模验证，禁止用第三方等级反向验证",
}


# ---------------------------------------------------------------------------
# v1.8 口径一致性三视图
# ---------------------------------------------------------------------------
VIEW_COMMENTS["v_feature_coverage_effective"] = (
    "有效特征覆盖视图（v1.8）：修 v_asof_feature_coverage 只扫 ads_feature_asof "
    "而把 m_funding / investor_prestige 报成 0 的口径分叉。按 "
    "(as_of_policy, feature_name) 用旁路表实测值替换这两列，其余 12 个零覆盖特征"
    "保持 0（真无数据源，不造值）。原视图保持不动，已发布契约与 ASOF_VER 不受影响。"
    "取数仍须按双键 LEFT JOIN v_feature_asof_funding；本视图只用于回答「覆盖多少」，"
    "不直接产出建模特征。"
)
VIEW_NOTES["v_feature_coverage_effective"] = {
    "as_of_policy": "特征切面口径：cohort=认定前 / due_minus_1=到期前一年；一次实验固定单一口径",
    "feature_name": "特征名；与 ads_feature_asof 的 29 个特征一一对应，一行一个 (口径, 特征)",
    "n_sample": "该口径下的样本行数（307 家企业 × 1 行）",
    "n_available": "实际非空的特征行数；旁路两列取 ads_feature_asof_funding 实测值，其余取主宽表",
    "coverage": "n_available / n_sample，四位小数；0 表示该特征在该口径下完全不可用",
    "coverage_source": "覆盖值来源：side_table=旁路表补算 / main_wide_table=as-of 主宽表",
    "source_object": "具体取数对象（表名.列名），便于反向对账",
    "requires_left_join": "1=该特征的真实值在旁路表，必须双键 LEFT JOIN 才能取到；0=主宽表原生列",
}

VIEW_COMMENTS["v_graph_slice_annual"] = (
    "图谱年度切片规模台账（v1.8，评审报告 §5.2(1) / §5.3）：按 "
    "fact_patent.app_year <= T 累计，29 个年份 × 4 个指标共 116 行。"
    "关联键用 fact_patent.patent_id（全量 32,969 行），不用已去重的 "
    "v_patent_master.patent_id_repr（会漏 19% 的 IPC / 发明人边）。"
    "物理 ads_graph_node/edge.time_slice 仍全为 0 = 全期累计（既有契约口径，"
    "build_graph_v2 幂等重建会写回 0），年度切片一律走本组视图，禁止 UPDATE 物理表。"
    "末年 belongs_ipc 累计 51,795 与预置图 51,776 差 19 条，来自 IPC 版本号归一后并边。"
)
VIEW_NOTES["v_graph_slice_annual"] = {
    "time_slice": "切片年份 T（1992–2026，共 29 个有专利申请的年份）",
    "metric": "指标名：n_node_patent / n_edge_files_patent / n_edge_belongs_ipc / n_edge_invented_by",
    "n_in_year": "该年份新增的节点或边数（按申请年分组）",
    "n_cumulative": "截至该年（含）的累计节点或边数，单调不减；末年可与 ads_graph_edge 逐类型对账",
}

VIEW_COMMENTS["v_graph_slice_annual_edge"] = (
    "图谱年度切片边级视图（v1.8）：README「自建年度切片」三条 SQL 的库内落地版，"
    "把 files_patent / belongs_ipc / invented_by 三类边按 T 展开。"
    "IPC 节点 ID 按 _norm_ipc 口径剥掉 WIPO 版本号后缀，与预置图节点对齐。"
    "行数随 T 累计增长（末级约 16 万行，全视图为各 T 叠加），查询务必带 "
    "WHERE time_slice = :T；视图是惰性的，不物化、不占库文件空间。"
)
VIEW_NOTES["v_graph_slice_annual_edge"] = {
    "time_slice": "切片年份 T；查询必须带此条件，否则会把 29 个 T 的边全部展开",
    "src_type": "源节点类型：enterprise / patent",
    "src_id": "源节点 ID（企业 ENT+12hex 或专利公开号）",
    "dst_type": "目标节点类型：patent / ipc / inventor",
    "dst_id": "目标节点 ID；IPC 已剥 WIPO 版本号后缀，与 ads_graph_node 对齐",
    "edge_type": "边类型：files_patent / belongs_ipc / invented_by（三类均可按年份切片）",
    "weight": "边权：files_patent=1.0；belongs_ipc / invented_by 主项 1.0、次要项 0.5",
}


# ============================================================================
# v1.9 标签方向纠正 + 多标签测评（P1，2026-11-09，零采集）
# 方向纪律：本组所有 y_* / credit_label 一律 1=好企业(正例)、0=坏企业(负例)、
#           NULL=不可判定；旧 ads_label.label_value 是风险预警方向(1=断档)，保留兼容。
# ============================================================================
VIEW_COMMENTS["v_label_direction"] = (
    "标签方向对照（v1.9）：纠正旧文档把 label_value=1 的 21 家断档称为「正例」的错误。"
    "本项目研究企业好坏 / 信用评价，正例=好企业=资质存续（286 家, label_value 0），"
    "负例=坏企业=资质断档（21 家, label_value 1）。底表数值绑定已发布 v1.4.0 快照与"
    "12 个契约，禁止原地 UPDATE，故以并列视图给出信用方向。"
)
VIEW_NOTES["v_label_direction"] = {
    "enterprise_id": "企业 ID（ENT + 12 位 hex），仅含 307 家已打标企业",
    "label_task": "标签任务名，当前仅 qual_survival",
    "risk_label": "风险预警方向的原值（= ads_label.label_value）：1=断档/坏，0=存续/好",
    "credit_label": "企业好坏方向的标签（= 1 - risk_label）：1=正例/好企业，0=负例/坏企业",
    "credit_class": "按企业好坏口径的类名：positive=好企业，negative=坏企业",
    "positive_definition": "正例定义常量：1=资质正常存续 / 续期成功（好企业）",
    "negative_definition": "负例定义常量：0=资格到期后未再出现 / 断档（坏企业）",
    "definition_ver": "标签定义版本（与 ads_label 一致，本次未升版、未改口径值）",
    "direction_note": "方向纠正说明：禁止再把 21 家断档称为正例，禁止原地 UPDATE 底表",
}

VIEW_COMMENTS["v_model_train_ready_credit"] = (
    "正确方向的训练入口（v1.9）：与 v_model_train_ready 同 17 列数据 + 2 列方向说明，"
    "label 翻转为 1 - 原 label，得到 286 正例（好企业）/ 21 负例（坏企业）。"
    "历史 AUC≈0.52 是对风险方向标签算的，翻成信用方向后为 0.48，两者都表示无判别力。"
)
VIEW_NOTES["v_model_train_ready_credit"] = {
    **VIEW_NOTES["v_model_train_ready"],
    "label": "目标标签（企业好坏方向）：1=正例/好企业(资质存续)，0=负例/坏企业(资质断档)",
    "label_direction": "方向标识常量 credit_good_positive，防止与旧视图混淆",
    "positive_class": "正例定义常量：1=好企业(存续)，0=坏企业(断档)",
}

VIEW_COMMENTS["v_label_mechanism_credit"] = (
    "标签机制台账（v1.9 正确方向）：与 v_label_mechanism 同分组，但 n_positive 现在"
    "真的是「好企业」数。合计 286 正例 / 21 负例，仍钉住 n_events 与标签完全共线的事实。"
)
VIEW_NOTES["v_label_mechanism_credit"] = {
    "n_events": "资质认定次数（1 次 → 全为负例/断档；>=2 次 → 全为正例/存续）",
    "cohort_year": "队列年（首次认定年）",
    "n_enterprise": "该组企业数",
    "n_positive": "该组正例数（好企业 / 资质存续）",
    "n_negative": "该组负例数（坏企业 / 资质断档）",
    "positive_rate": "正例率（好企业占比）；与旧视图的 positive_rate 互补为 1",
    "direction_note": "方向说明常量：1=好企业/正例，0=坏企业/负例",
}

VIEW_COMMENTS["v_enterprise_label_matrix"] = (
    "多标签测评矩阵（v1.9 / P1，零采集）：500 家全覆盖，四轴 6 个二值锚点 + 3 个有序锚点。"
    "所有二值标签一律 1=好/正例、0=坏/负例、NULL=不可判定；NULL 不计入票数，"
    "193 家未打标企业不会被算成坏企业。A/D 轴相对独立，B(资质阶梯)与 C(资质存续)"
    "同源于公示名单，不构成独立印证。阈值写死在 DDL 里（阶梯>=3 / 信用>=11 / 技术>=4）。"
)
VIEW_NOTES["v_enterprise_label_matrix"] = {
    "enterprise_id": "企业 ID（ENT + 12 位 hex），500 家全覆盖",
    "name_display": "企业显示名",
    "y_hard_outcome": "A 轴硬结果：1=无严重失信/经营异常/非开业(好)，0=有(坏)，NULL=字段缺失(37 家)",
    "y_risk_free": "A 轴辅助：1=risk_negative_cnt=0(好)，0=有风险负面(坏)；500 家全覆盖",
    "y_survival": "C 轴资质存续：1=好企业/正例(286)，0=坏企业/负例(21)，NULL=未打标(193)",
    "y_qual_ladder_good": "B 轴二值：三项资质标志全齐(阶梯>=3)=1，共 45 家",
    "y_qcc_credit_good": "D 轴二值：qcc_credit_level_ord>=11 = 1，共 382 家；分档复用会形成循环定义",
    "y_qcc_tech_good": "D 轴二值：qcc_tech_level_ord>=4 = 1，共 157 家；分档复用会形成循环定义",
    "y_qual_ladder": "B 轴有序锚点：科技型中小 / 高企 / 小巨人三项标志之和（1–3），不参与投票",
    "y_qcc_credit": "D 轴有序锚点：第三方信用等级序数（1–12），不参与投票",
    "y_qcc_tech": "D 轴有序锚点：第三方技术等级序数（1–5），不参与投票",
    "n_labels_observed": "6 个二值锚点中非 NULL 的个数（4–6），NULL 不计入",
    "n_good": "好标签票数（值为 1 的锚点数）",
    "n_bad": "坏标签票数（值为 0 的锚点数）；n_good + n_bad = n_labels_observed",
    "label_agreement": "标签一致度 = n_good / n_labels_observed（0–1）；仅描述锚点一致性，不是模型置信度",
    "axis_note": "独立性边界常量：A/D 相对独立，B/C 同源于公示名单，不构成独立印证",
}

VIEW_COMMENTS["v_enterprise_multilabel_grade"] = (
    "多标签五档（v1.9 / P1）：硬约束优先（y_hard_outcome=0 → E），"
    "y_survival=0 或 y_risk_free=0 → D，其余按好标签票数 n_good>=5 → A、>=4 → B、"
    "否则 C。实测 A 81 / B 176 / C 157 / D 83 / E 3，与 L0 单标签分档仅 58.8% 同档。"
    "⚠️ 分档判据用了 y_survival / y_hard_outcome，再用这两列算各档正例率是循环定义，"
    "不能当外部效度；静态规则基线，不得入模验证、不得报准确率。"
)
VIEW_NOTES["v_enterprise_multilabel_grade"] = {
    "enterprise_id": "企业 ID，500 家全覆盖",
    "name_display": "企业显示名",
    "y_survival": "C 轴资质存续锚点（1=好/正例，0=坏/负例，NULL=未打标）",
    "y_hard_outcome": "A 轴硬结果锚点（0 → E 档硬约束）",
    "y_risk_free": "A 轴风险负面锚点（0 → D 档）",
    "grade_multilabel": "多标签五档：A 引领 / B 优质 / C 稳健 / D 观察 / E 预警",
    "grade_code": "档次首字母 A–E，便于与 L0 的 grade_code 比对",
    "grade_l0": "v_enterprise_grade_l0 的单标签规则分档（对照用）",
    "is_consistent_with_l0": "两版档次首字母是否相同（1 一致 / 0 漂移）；全库 294/500 一致",
    "n_labels_observed": "有效锚点数（4–6）",
    "n_good": "好标签票数，A/B 档主序",
    "n_bad": "坏标签票数",
    "label_agreement": "标签一致度（0–1）",
    "grade_ver": "分档规则版本 l1_multilabel_v1.0",
    "scope_note": "适用边界常量：B/C 不独立、循环定义、禁止报准确率与用 D 轴反向验证",
}

VIEW_COMMENTS["v_multilabel_eval_summary"] = (
    "交叉测评汇总长表（v1.9 / P1）：按多标签档次给出家数、平均一致度、与 L0 同档数、"
    "资质存续正例率、硬结果正例率，另有全库一致率与锚点覆盖率。"
    "⚠️ 资质存续 / 硬结果两列是循环定义（分档判据用了这两个锚点），只用于暴露口径，"
    "不得当外部效度结论；E 档 3 家、D 档 83 家，点估计无意义，每档必须带家数与置信区间。"
)
VIEW_NOTES["v_multilabel_eval_summary"] = {
    "metric": "测评指标：档次日数 / 资质存续正例率 / 硬结果正例率 / 多标签 vs L0 一致 / 标签锚点覆盖率",
    "group_value": "分组值：多标签档次（A–E）或 ALL / 锚点名",
    "n_enterprise": "该组企业数",
    "n_positive": "该组正例（好企业）数；仅分母非空的样本计入",
    "n_observed": "该指标的有效分母；未打标 / 字段缺失企业不计入",
    "positive_rate": "正例率 = n_positive / n_observed；循环定义列见视图注释",
    "mean_agreement": "该档平均标签一致度（仅档次日数行有值）",
    "n_same_l0": "该档与 L0 同档的家数（仅档次日数行有值）",
    "note": "口径警示：分母排除规则、循环定义边界、样本塌陷提示",
}


def view_note_for(view: str, column: str) -> str:
    """视图列说明：视图专属 → 特征复用 → 通用。"""
    return (VIEW_NOTES.get(view, {}).get(column)
            or FEATURE_NOTES.get(column)
            or COMMON.get(column)
            or "")


def view_comment(view: str) -> str:
    return VIEW_COMMENTS.get(view, "")

# ---------------------------------------------------------------------------
# v2.0 A 轴司法违约 + 主要人员（2026-11-11 新增并列层）
# 纪律：本次只新增对象，不改任何已发布视图；复合事件是「候选锚点」而非正式标签。
# ---------------------------------------------------------------------------
TABLE_COMMENTS.update({
    "ods_qcc_judicial": "企查查回传司法违约明细（一行一条）：失信被执行人 / 被执行人 / 终本案件，"
                        "34 条 / 6 户。三类金额语义不同，分列 + amount_kind 标注，禁止无条件相加；"
                        "1 条 '-' 日期已清洗为 NULL，1 户企业名经别名归一映射到库内登记名",
    "ods_qcc_person": "企查查回传主要人员明细（一行一人），清洗后 2079 人 / 490 户。"
                      "原始 2569 行含 490 行「每户表头」脏行（姓名='姓名'、职务='职务'）已剔除；"
                      "用户主表「高管_人数」仍是未清洗口径，见 ods_qcc_axis_a_snapshot",
    "ods_qcc_axis_a_snapshot": "用户《合并_500家_企业主表》本轮新增 17 列的原始快照（500 行），"
                               "保留未清洗口径仅供追溯与对照。⚠️ n_person_raw 每户多计 1 人；"
                               "amount_wan_raw 把涉案金额 / 执行标的 / 未履行金额三类混加，"
                               "禁止当单一「未履行金额」字段使用",
})

VIEW_COMMENTS.update({
    "v_axis_a_judicial": "A 轴司法违约企业层聚合（500 行，LEFT JOIN 无事件补 0）："
                         "三类事件条数、三类金额分列、法院数、首末事件日。"
                         "独立于公示名单的行政/司法记录，是 issue ② 复合负面事件的新原料",
    "v_enterprise_person_summary": "主要人员企业层汇总（500 行）：清洗口径人数 + 职务计数，"
                                   "并与主表原始口径对照给出每户剔除的表头脏行数；"
                                   "10 户无人员数据标 source_missing，不造值",
    "v_axis_a_compound_event": "A 轴复合负面事件【并列候选】（500 行）："
                               "司法违约 ∪ v1 硬结果（严重失信 / 经营异常 / 非开业）。"
                               "1=无事件(好) / 0=有事件(坏) / NULL=不可判定。"
                               "⚠️ 未替换 v_enterprise_label_matrix.y_hard_outcome，"
                               "未改五档；正式切换需另一次升版拍板",
    "v_axis_a_grade_cross": "复合事件 × 多标签五档交叉表（5 行）：各档事件数、可观测分母、事件率、"
                            "纯司法命中数、v1 硬结果数、新增 E 档候选数。"
                            "用于检验「A→E 事件率单调递增」；实测 D 档为 0 不单调，"
                            "且总事件仅 6 家、置信区间极宽，禁止当性能结论",
})

VIEW_NOTES.update({
    "v_axis_a_judicial": {
        "n_dishonest": "失信被执行事件条数（本轮 1 条）",
        "n_executed": "被执行事件条数（本轮 1 条）",
        "n_terminal": "终本案件条数（本轮 32 条）",
        "n_case_total": "司法事件总条数；>0 即 has_judicial_event=1",
        "amount_dishonest_yuan": "失信类「涉案金额」合计（元），与另两类口径不同",
        "amount_executed_yuan": "被执行类「执行标的」合计（元），本轮全为 0",
        "amount_unperformed_yuan": "终本类「未履行金额」合计（元），是三类里唯一语义为未履行的",
        "n_court": "涉及执行法院去重数",
        "first_event_date": "最早事件日期（发布日期 / 立案日期 / 终本日期，三类语义不同）",
        "last_event_date": "最晚事件日期",
        "has_judicial_event": "是否有司法违约事件（1/0）",
        "event_ver": "事件口径版本 judicial_qcc_v1；无事件企业为 NULL",
        "amount_note": "常量警示：三类金额语义不同，禁止无条件相加",
    },
    "v_enterprise_person_summary": {
        "legal_rep": "库内法定代表人（dim_enterprise.legal_rep）",
        "n_person_clean": "清洗口径主要人员数（剔除表头脏行）",
        "n_legal_rep_in_list": "主要人员名单里与法定代表人同名的人数",
        "n_chairman": "职务含「董事长」人数（子串匹配，与「董事」会重复计数）",
        "n_director": "职务含「董事」人数",
        "n_supervisor": "职务含「监事」人数",
        "n_person_raw": "用户主表未清洗口径人数（每户多计 1 行表头）",
        "n_header_rows_dropped": "本户剔除的表头脏行数（有人员数据的户恒为 1）",
        "coverage_state": "qcc_person_v1=有数据 / source_missing=源未回传（10 户），不造值",
    },
    "v_axis_a_compound_event": {
        "y_hard_outcome_v1": "v1.9 正式硬结果锚点（原样引用，未改动）",
        "n_case_total": "司法事件条数（来自 v_axis_a_judicial）",
        "has_judicial_event": "是否有司法事件（1/0）",
        "y_compound_v2": "复合候选锚点：司法事件或 v1 硬结果任一命中即 0(坏)；"
                         "v1 为 NULL 且无司法事件时仍为 NULL(不可判定)",
        "n_event_sources": "命中的独立来源数（司法 / v1 硬结果，0–2）",
        "event_sources": "命中的来源名，空格分隔",
        "scope_note": "常量警示：并列候选，未替换正式标签",
    },
    "v_axis_a_grade_cross": {
        "grade_v1": "v1.9 正式多标签档次（A–E），本视图未改动分档",
        "n_enterprise": "该档企业数",
        "n_compound_adverse": "该档复合负面事件数（y_compound_v2=0）",
        "n_observable": "可观测分母（排除 y_compound_v2 IS NULL）",
        "adverse_rate": "事件率 = n_compound_adverse / n_observable；"
                        "总事件仅 6 家，每档置信区间极宽，禁止当性能结论",
        "n_judicial_only": "该档纯司法命中数",
        "n_hard_v1": "该档 v1 硬结果命中数",
        "n_new_e_candidate": "该档因复合事件而应升为 E 预警的候选数（原档非 E）",
    },
})

# ---------------------------------------------------------------------------
# v2.1 商标明细 + 产品节点（2026-11-12 新增并列层）
# 纪律：产品节点是「尼斯核定类别」粒度，**未并入 ads_graph_node 主图**；
#       29 帧时序切面 / 图结构契约 / 标签与五档逐项不动。
#       立项六类实体只能写「类别粒度部分闭合，SKU 级仍缺」。
# ---------------------------------------------------------------------------
TABLE_NOTES.update({
    "bridge_enterprise_product": {
        "bridge_id": "桥接行自增主键（一行＝一家企业命中一个产品类）",
        "product_id": "产品节点 ID，外键 → dim_product_nice_class.product_id；只指向 35 个产品类",
    },
    "dim_product_nice_class": {
        "class_kind": "product=产品类（35 个，可作节点）/ service=服务类（10 个，不作节点）",
    },
})

TABLE_COMMENTS.update({
    "ods_qcc_trademark": "企查查回传商标贴源明细（一行一条商标）：8004 条 / 444 家 / "
                         "尼斯 1–45 类。状态 39 种保留原文，另给 is_registered"
                         "（以「已注册」开头，合计 5257，与主表「商标_有效件数」守恒）；"
                         "1 条申请日期 '-'、2245 条注册公告日期 '-' 已清洗为 NULL；"
                         "企业名经主表 QCC 现用名/曾用名桥接，444 家 100% 命中",
    "dim_product_nice_class": "尼斯分类维表 / 产品节点候选（45 行）：1–34 + 40 共 35 个产品类"
                              " is_product_node=1；35–39、41–45 共 10 个服务类虽实际有"
                              " 1902 条商标，但按用户口径不作产品节点。"
                              "⚠️ 粒度是「类别」不是 SKU 产品，也不是商标名称",
    "bridge_enterprise_product": "企业—产品类桥接表（1418 行 / 433 户 / 6102 条产品类商标），"
                                 "只保留 35 个产品类的 (enterprise_id, product_id) 组合，"
                                 "服务类一律不进。产品节点在并列层，未插入 ads_graph_node",
})

VIEW_COMMENTS.update({
    "v_product_node": "产品节点视图（35 行，只含产品类）：covered_firms_actual 由桥接表现场重算，"
                      "与用户 CSV 的 covered_firms_stated 逐类比对（stated_match 全 1）。"
                      "⚠️ 尼斯类别粒度、非 SKU；并列层，未并入主图",
    "v_enterprise_trademark_summary": "企业层商标汇总（500 行，无商标企业补 0）：一律以贴源明细重算。"
                                      "⚠️ n_brand_exact 为精确去重口径，与用户主表「商标_品牌数」"
                                      "存在 68 家差异（归一规则未反推），两者禁止混用",
    "v_six_entity_coverage": "立项六类实体覆盖（6 行），现场纠正用户 xlsx 两处口径："
                             "人员来源明细清洗后 2079 人 / 490 户（原写 2569 含 490 行表头脏行，"
                             "且它不是图节点，图内人员＝发明人 inventor 15955）；"
                             "产品为 35 个类别节点 / 433 户 / 86.6%，图节点数 0，"
                             "状态「类别粒度部分闭合」，禁止宣称六类已完整覆盖",
    "v_product_grade_cross": "产品类覆盖 × 已发布多标签五档交叉（5 行，并列观察量）："
                             "各档有商标户数、有产品节点户数、平均产品类数、多类企业数。"
                             "⚠️ 未进入标签定义与分档规则，不得当评级有效性证据",
})

VIEW_NOTES.update({
    "v_product_node": {
        "product_id": "产品节点 ID（PRD001…PRD045 中 is_product_node=1 的 35 个）",
        "product_name": "节点名，如「7类机械设备」；是类别名不是 SKU 产品名",
        "nice_class": "尼斯分类号 1–45（产品类实际为 1–34 与 40）",
        "class_name": "类别名，如「机械设备」",
        "covered_firms_stated": "用户《产品节点_尼斯分类.csv》给出的覆盖企业数；服务类写 0 是有意口径",
        "covered_firms_actual": "由 bridge_enterprise_product 现场重算的覆盖企业数",
        "n_trademark": "该类下企业商标条数合计（仅产品类，合计 6102）",
        "n_registered": "其中状态以「已注册」开头的条数",
        "first_apply_date": "该类下最早商标申请日期",
        "stated_match": "1=用户 CSV 覆盖数与实际重算一致；本轮 35 行应全为 1",
        "is_product_node": "常量 1；服务类不进本视图",
        "node_note": "常量警示：尼斯类别粒度、非 SKU、未并入 ads_graph_node 主图",
    },
    "v_enterprise_trademark_summary": {
        "enterprise_id": "企业代理键（dim_enterprise）",
        "name_display": "库内登记企业名（非回传原文）",
        "n_trademark": "该企业商标条数（贴源明细重算，500 户合计 8004）",
        "n_registered": "其中「已注册」条数（合计 5257，与主表「商标_有效件数」守恒）",
        "n_brand_exact": "商标名精确去重数（排除 ''/'-'/'图形'）；⚠️ 与主表「商标_品牌数」有 68 家差异，禁止混用",
        "n_product_class": "命中的产品类（尼斯 35 类）去重数",
        "n_service_class": "命中的服务类（尼斯 10 类）去重数；服务类不作产品节点",
        "n_product_link": "该企业—产品类桥接行数",
        "n_product_trademark": "桥接覆盖的产品类商标条数",
        "first_apply_date": "最早商标申请日期（NULL 日期已排除）",
        "first_apply_year": "最早申请年份，由 first_apply_date 截取",
        "has_trademark": "1=有商标（444 家）/ 0=无商标（56 家）",
        "brand_note": "常量警示：品牌数口径与主表不同，禁止混用",
    },
    "v_six_entity_coverage": {
        "entity_type": "立项六类实体：企业 / 专利 / 投资机构 / 人员 / 领域 / 产品",
        "node_type": "对应 ads_graph_node.node_type；产品为「（未入主图）」",
        "n_in_graph": "实际入图节点数（现场取自 ads_graph_node）；产品恒为 0",
        "n_source_rows": "来源明细/维表行数；人员为清洗后 2079，产品为 35 个类别",
        "n_covered_firms": "覆盖企业户数；产品为 433",
        "coverage_rate": "覆盖率；产品 433/500=0.866",
        "coverage_state": "完整入图 / 类别粒度部分闭合；产品不得写成「完整」",
        "note": "口径说明与警示：人员数≠图节点数、SKU 级产品仍缺、禁止宣称六类已完整覆盖",
    },
    "v_product_grade_cross": {
        "grade_multilabel": "v1.9 正式多标签档次 A–E（本视图未改动分档）",
        "n_enterprise": "该档企业数（A81 / B176 / C157 / D83 / E3）",
        "n_with_trademark": "该档有商标的企业数",
        "n_with_product_node": "该档命中至少一个产品类节点的企业数",
        "avg_product_class": "该档平均产品类数（并列观察量，不是评级因子）",
        "n_multi_class": "该档产品类数 >=3 的企业数",
        "cross_note": "常量警示：并列观察量，未进入标签定义与分档规则",
    },
})

# ---------------- v3.0 扩样（3000 家）并列层（2026-11-18 新增）----------------
# 主表 dim_enterprise 从 500 扩到 3000 家；is_sample 区分原 500 与新增 2500，
# 已发布论文口径（五档/训练/契约）仍 pin is_sample='1'，防止结果漂移。
TABLE_NOTES["dim_enterprise"]["is_sample"] = (
    "样本标记：'1'=原 500 家核心样本 / '0'=v3.0 新增 2500 家；"
    "v3.0 全量口径下五档、画像、司法、人员等视图已放开到 3000 家全量；"
    "训练视图 v_model_train_ready 仍锚定 '1'（作为对照验证集），IPC/网络足迹/信用浙江/"
    "上市/融资深度/高企证书编号 6 项为字段级锚定缺口，仅 500 家可得"
)
VIEW_COMMENTS["v_enterprise_expansion_3000"] = (
    "v3.0 扩样对照视图：原 500 家核心样本 vs 新增 2500 家的规模与风险画像，"
    "用于扩样说明，不进入已发布的五档/训练口径"
)
VIEW_NOTES["v_enterprise_expansion_3000"] = {
    "n_total": "dim_enterprise 总户数（3000 = 原 500 + 新增 2500）",
    "n_core_500": "原 500 家核心样本数（is_sample='1'，论文口径 pin 集合）",
    "n_expansion_2500": "v3.0 新增企业数（is_sample='0'）",
    "n_exp_with_patent": "新增企业中有专利记录的企业数",
    "n_exp_risk_negative": "新增企业中命中风险负面特征的企业数",
    "n_exp_dishonest": "新增企业中命中失信/被执行记录的企业数",
    "n_exp_funded": "新增企业中有融资事件的企业数",
}

# ---------------- v3.0 上市关联 + 融资机构分级（2026-11-18 新增 16 列）----------------
TABLE_NOTES["dim_enterprise"].update({
    "上市状态": "资本市场状态：非上市/已上市等（来自 F10 名录，按代码前缀分板块校正）",
    "股票代码": "股票代码；非上市企业为 NULL。A股5户（含新识别的宇树科技688836）+新三板68户",
    "股票简称": "上市主体股票简称；非上市为 NULL",
    "上市主体全称": "上市/挂牌主体全称（可能为母子公司，不一定等同本企业）",
    "交易市场": "交易市场（上交所/深交所/股转系统等）",
    "上市关联类型": "上市关联类型：直接上市/参股关联/新三板挂牌等",
    "上市板块": "板块：未挂牌2912/新三板68/北交所其他8/其他7/主板1/科创板2/创业板2",
    "是否A股上市": "是否 A 股上市：是=5 户（沪深主板/科创板/创业板），否=其余",
    "是否新三板": "是否新三板挂牌：是=68 户；挂牌属资本市场接触，对成长轨迹有意义",
    "上市状态_原": "上市状态原始值（未做代码前缀校正前，含 8 开头误判），保留供追溯",
    "融资_最高机构级别": "参与融资的机构最高分级 A/B/C/D（继承旧572家名录+规则判定），覆盖446户",
    "融资_级别分值": "最高机构级别对应分值（A/B/C/D 量化）",
    "融资_顶级机构数": "参与融资的 A/B 级顶级机构数量",
    "融资_机构匹配数": "可与旧机构名录匹配的分级机构数（覆盖96户）",
    "融资_机构活跃度": "机构出现次数聚合的活跃度指标（覆盖446户，0=无融资）",
    "融资_国资基金数": "参与融资的国资/政府基金数（38 户 >0）",
    # v3.0 高企证书编号 4 列（2026-11-19，由荣誉明细 s69_cert_number.py 提取并入）
    "高企证书编号": "最新一次高新技术企业证书编号（GR+认定年份4位+地区码2位+序号6位，可解码）；覆盖 2,505/3,000（83.5%），空为 NAN",
    "高企编号_最新年": "最新高企证书认定年份（编号解码所得）；覆盖 2,715/3,000（90.5%）",
    "高企认定次数": "荣誉明细中高企认定次数：1次2,354户/2次361户/0次285户；多次认定反映研发持续投入，覆盖 3,000/3,000",
    "高企证书编号_全部": "历年高企证书编号拼接（如 2023:GR202333007771;2020:GR2020...），按年份倒序；覆盖 2,715/3,000",
})


# ---- v3.2 贴源整合表（12-24 s109，214 列）列说明（由字段说明 sheet 生成）----
TABLE_NOTES["ods_integrated_master_20261224"] = {
    '序号': '序号（认定名单原始字段）',
    '企业名称': '企业名称（认定名单原始字段）',
    '认定批次': '认定批次（认定名单原始字段）',
    '地市_名单': '地市_名单（认定名单原始字段）',
    '地市判定': '地市判定（认定名单原始字段）',
    '来源分组': '来源分组（认定名单原始字段）',
    '统一社会信用代码': '统一社会信用代码（认定名单原始字段）',
    '现用名称': '现用名称（来源：3000家_主表.csv，源列 现用名称）',
    '登记状态': '登记状态（来源：3000家_主表.csv，源列 登记状态）',
    '成立日期': '成立日期（来源：3000家_主表.csv，源列 成立日期）',
    '法定代表人': '法定代表人（来源：3000家_主表.csv，源列 法定代表人）',
    '注册资本': '注册资本（来源：3000家_主表.csv，源列 注册资本）',
    '实缴资本': '实缴资本（来源：3000家_主表.csv，源列 实缴资本）',
    '参保人数': '参保人数（来源：3000家_主表.csv，源列 参保人数）',
    '企业类型': '企业类型（来源：3000家_主表.csv，源列 企业类型）',
    '所属区县': '所属区县（来源：3000家_主表.csv，源列 所属区县）',
    '所属城市': '所属城市（来源：3000家_主表.csv，源列 所属城市）',
    '企业规模': '企业规模（来源：3000家_主表.csv，源列 企业规模）',
    '企查分': '企查分（来源：3000家_主表.csv，源列 企查分）',
    '信用等级': '信用等级（来源：3000家_主表.csv，源列 信用等级）',
    '科创分': '科创分（来源：3000家_主表.csv，源列 科创分）',
    '国标行业大类': '国标行业大类（来源：3000家_主表.csv，源列 国标行业大类）',
    '国标行业小类': '国标行业小类（来源：3000家_主表.csv，源列 国标行业小类）',
    '经营范围': '经营范围（来源：3000家_主表.csv，源列 经营范围）',
    '官网': '官网（来源：3000家_主表.csv，源列 官网）',
    '电话': '电话（来源：3000家_主表.csv，源列 电话）',
    '是否小微': '是否小微（来源：3000家_主表.csv，源列 是否小微）',
    '最新年报营业收入': '最新年报营业收入（来源：3000家_主表.csv，源列 最新年报营业收入）',
    '是否小巨人': '是否小巨人（来源：3000家_主表.csv，源列 是否小巨人）',
    '是否高企': '是否高企（来源：3000家_主表.csv，源列 是否高企）',
    '是否科技型中小': '是否科技型中小（来源：3000家_主表.csv，源列 是否科技型中小）',
    '是否专精特新': '是否专精特新（来源：3000家_主表.csv，源列 是否专精特新）',
    '高企认定年份': '高企认定年份（来源：3000家_主表.csv，源列 高企认定年份）',
    '高企有效期至': '高企有效期至（来源：3000家_主表.csv，源列 高企有效期至）',
    '资质证书_条数': '资质证书_条数（来源：3000家_主表.csv，源列 资质证书_条数）',
    '资质证书_有效数': '资质证书_有效数（来源：3000家_主表.csv，源列 资质证书_有效数）',
    '体系认证数': '体系认证数（来源：3000家_主表.csv，源列 体系认证数）',
    '产品认证数': '产品认证数（来源：3000家_主表.csv，源列 产品认证数）',
    '软件产品证书数': '软件产品证书数（来源：3000家_主表.csv，源列 软件产品证书数）',
    '知识产权贯标数': '知识产权贯标数（来源：3000家_主表.csv，源列 知识产权贯标数）',
    '发证机构数': '发证机构数（来源：3000家_主表.csv，源列 发证机构数）',
    '专利数': '专利数（来源：3000家_主表.csv，源列 专利数）',
    '发明专利数': '发明专利数（来源：3000家_主表.csv，源列 发明专利数）',
    '实用新型数': '实用新型数（来源：3000家_主表.csv，源列 实用新型数）',
    '外观设计数': '外观设计数（来源：3000家_主表.csv，源列 外观设计数）',
    '发明占比': '发明占比（来源：3000家_主表.csv，源列 发明占比）',
    '首件申请年': '首件申请年（来源：3000家_主表.csv，源列 首件申请年）',
    '末件申请年': '末件申请年（来源：3000家_主表.csv，源列 末件申请年）',
    '专利申请年数': '专利申请年数（来源：3000家_主表.csv，源列 专利申请年数）',
    '商标件数': '商标件数（来源：3000家_主表.csv，源列 商标件数）',
    '商标有效数': '商标有效数（来源：3000家_主表.csv，源列 商标有效数）',
    '产品类别数': '产品类别数（来源：3000家_主表.csv，源列 产品类别数）',
    '服务类别数': '服务类别数（来源：3000家_主表.csv，源列 服务类别数）',
    '产品类别': '产品类别（来源：3000家_主表.csv，源列 产品类别）',
    '品牌数': '品牌数（来源：3000家_主表.csv，源列 品牌数）',
    '股东数': '股东数（来源：3000家_主表.csv，源列 股东数）',
    '高管人数': '高管人数（来源：3000家_主表.csv，源列 高管人数）',
    '高管_董事数': '高管_董事数（来源：3000家_主表.csv，源列 高管_董事数）',
    '高管_监事数': '高管_监事数（来源：3000家_主表.csv，源列 高管_监事数）',
    '高管_经理数': '高管_经理数（来源：3000家_主表.csv，源列 高管_经理数）',
    '高管_财务负责人数': '高管_财务负责人数（来源：3000家_主表.csv，源列 高管_财务负责人数）',
    '年报社保人数': '年报社保人数（来源：3000家_主表.csv，源列 年报社保人数）',
    '年报营业总收入': '年报营业总收入（来源：3000家_主表.csv，源列 年报营业总收入）',
    '年报从业人数': '年报从业人数（来源：3000家_主表.csv，源列 年报从业人数）',
    '司法_失信条数': '司法_失信条数（来源：3000家_主表.csv，源列 司法_失信条数）',
    '司法_被执行条数': '司法_被执行条数（来源：3000家_主表.csv，源列 司法_被执行条数）',
    '司法_终本条数': '司法_终本条数（来源：3000家_主表.csv，源列 司法_终本条数）',
    '司法_金额合计万元': '司法_金额合计万元（来源：3000家_主表.csv，源列 司法_金额合计万元）',
    '司法_有违约': '司法_有违约（来源：3000家_主表.csv，源列 司法_有违约）',
    '融资_笔数': '融资_笔数（来源：3000家_主表.csv，源列 融资_笔数）',
    '融资_轮次数': '融资_轮次数（来源：3000家_主表.csv，源列 融资_轮次数）',
    '融资_机构数': '融资_机构数（来源：3000家_主表.csv，源列 融资_机构数）',
    '融资_首次年': '融资_首次年（来源：3000家_主表.csv，源列 融资_首次年）',
    '融资_末次年': '融资_末次年（来源：3000家_主表.csv，源列 融资_末次年）',
    '科创等级': '科创等级（来源：3000家_主表.csv，源列 科创等级）',
    '最新年报年份': '最新年报年份（来源：3000家_主表.csv，源列 最新年报年份）',
    '国标行业中类': '国标行业中类（来源：3000家_主表.csv，源列 国标行业中类）',
    '企查查行业大类': '企查查行业大类（来源：3000家_主表.csv，源列 企查查行业大类）',
    '企查查行业中类': '企查查行业中类（来源：3000家_主表.csv，源列 企查查行业中类）',
    '营业期限': '营业期限（来源：3000家_主表.csv，源列 营业期限）',
    '纳税人资质': '纳税人资质（来源：3000家_主表.csv，源列 纳税人资质）',
    '曾用名': '曾用名（来源：3000家_主表.csv，源列 曾用名）',
    '英文名': '英文名（来源：3000家_主表.csv，源列 英文名）',
    '通信地址': '通信地址（来源：3000家_主表.csv，源列 通信地址）',
    '邮箱': '邮箱（来源：3000家_主表.csv，源列 邮箱）',
    '注册号': '注册号（来源：3000家_主表.csv，源列 注册号）',
    '组织机构代码': '组织机构代码（来源：3000家_主表.csv，源列 组织机构代码）',
    '纳税人识别号': '纳税人识别号（来源：3000家_主表.csv，源列 纳税人识别号）',
    '参保人数所属年报': '参保人数所属年报（来源：3000家_主表.csv，源列 参保人数所属年报）',
    '更多电话': '更多电话（来源：3000家_主表.csv，源列 更多电话）',
    '更多邮箱': '更多邮箱（来源：3000家_主表.csv，源列 更多邮箱）',
    '上市状态': '上市状态（来源：3000家_主表.csv，源列 上市状态）',
    '股票代码': '股票代码（来源：3000家_主表.csv，源列 股票代码）',
    '股票简称': '股票简称（来源：3000家_主表.csv，源列 股票简称）',
    '上市主体全称': '上市主体全称（来源：3000家_主表.csv，源列 上市主体全称）',
    '交易市场': '交易市场（来源：3000家_主表.csv，源列 交易市场）',
    '上市关联类型': '上市关联类型（来源：3000家_主表.csv，源列 上市关联类型）',
    '融资_最高机构级别': '融资_最高机构级别（来源：3000家_主表.csv，源列 融资_最高机构级别）',
    '融资_级别分值': '融资_级别分值（来源：3000家_主表.csv，源列 融资_级别分值）',
    '融资_顶级机构数': '融资_顶级机构数（来源：3000家_主表.csv，源列 融资_顶级机构数）',
    '融资_机构匹配数': '融资_机构匹配数（来源：3000家_主表.csv，源列 融资_机构匹配数）',
    '上市板块': '上市板块（来源：3000家_主表.csv，源列 上市板块）',
    '是否A股上市': '是否A股上市（来源：3000家_主表.csv，源列 是否A股上市）',
    '是否新三板': '是否新三板（来源：3000家_主表.csv，源列 是否新三板）',
    '上市状态_原': '上市状态_原（来源：3000家_主表.csv，源列 上市状态_原）',
    '融资_机构活跃度': '融资_机构活跃度（来源：3000家_主表.csv，源列 融资_机构活跃度）',
    '融资_国资基金数': '融资_国资基金数（来源：3000家_主表.csv，源列 融资_国资基金数）',
    '高企证书编号': '高企证书编号（来源：3000家_主表.csv，源列 高企证书编号）',
    '高企编号_最新年': '高企编号_最新年（来源：3000家_主表.csv，源列 高企编号_最新年）',
    '高企认定次数': '高企认定次数（来源：3000家_主表.csv，源列 高企认定次数）',
    '高企证书编号_全部': '高企证书编号_全部（来源：3000家_主表.csv，源列 高企证书编号_全部）',
    '发明人数': '发明人数（来源：3000家_主表.csv，源列 发明人数）',
    '专利窗口数_至asof': '专利窗口数_至asof（来源：3000家_主表.csv，源列 专利窗口数_至asof）',
    '技术转化': '技术转化（来源：3000家_主表.csv，源列 技术转化）',
    '人员稳定性': '人员稳定性（来源：3000家_主表.csv，源列 人员稳定性）',
    '人员流失率_近3年': '人员流失率_近3年（来源：3000家_主表.csv，源列 人员流失率_近3年）',
    'IPC小类数': 'IPC小类数（来源：3000家_主表.csv，源列 IPC小类数）',
    'IPC小类熵': 'IPC小类熵（来源：3000家_主表.csv，源列 IPC小类熵）',
    'IPC部数': 'IPC部数（来源：3000家_主表.csv，源列 IPC部数）',
    'IPC大组数': 'IPC大组数（来源：3000家_主表.csv，源列 IPC大组数）',
    'IPC查询专利数': 'IPC查询专利数（来源：3000家_主表.csv，源列 IPC查询专利数）',
    '有效专利数': '有效专利数（来源：3000家_500专属_可重算补齐.csv，源列 有效专利数）',
    '授权率_有效除全部': '授权率_有效除全部（来源：3000家_500专属_可重算补齐.csv，源列 授权率_有效除全部）',
    '前3发明人集中度': '前3发明人集中度（来源：3000家_500专属_可重算补齐.csv，源列 前3发明人集中度）',
    '专利申请CAGR': '专利申请CAGR（来源：3000家_500专属_可重算补齐.csv，源列 专利申请CAGR）',
    '其中共同申请': '其中共同申请（来源：3000家_500专属_可重算补齐.csv，源列 其中共同申请）',
    '高管_姓名': '高管_姓名（来源：3000家_500专属_可重算补齐.csv，源列 高管_姓名）',
    '高管_董事长数': '高管_董事长数（来源：3000家_500专属_可重算补齐.csv，源列 高管_董事长数）',
    '高管_总经理数': '高管_总经理数（来源：3000家_500专属_可重算补齐.csv，源列 高管_总经理数）',
    '高管_法人是否在列': '高管_法人是否在列（来源：3000家_500专属_可重算补齐.csv，源列 高管_法人是否在列）',
    '商标_首件申请年': '商标_首件申请年（来源：3000家_500专属_可重算补齐.csv，源列 商标_首件申请年）',
    '商标_品牌样例': '商标_品牌样例（来源：3000家_500专属_可重算补齐.csv，源列 商标_品牌样例）',
    '荣誉_条数': '荣誉_条数（来源：3000家_500专属_可重算补齐.csv，源列 荣誉_条数）',
    '荣誉_是否科技型中小企业': '荣誉_是否科技型中小企业（来源：3000家_500专属_可重算补齐.csv，源列 荣誉_是否科技型中小企业）',
    'D7_专精特新类荣誉数': 'D7_专精特新类荣誉数（来源：3000家_500专属_可重算补齐.csv，源列 D7_专精特新类荣誉数）',
    'D2_高企认定(三源合并)': 'D2_高企认定(三源合并)（来源：3000家_500专属_可重算补齐.csv，源列 D2_高企认定(三源合并)）',
    '成立年限(年)': '成立年限(年)（来源：3000家_500专属_可重算补齐.csv，源列 成立年限(年)）',
    '是否更名': '是否更名（来源：3000家_500专属_可重算补齐.csv，源列 是否更名）',
    '专精特新认定年度': '专精特新认定年度（来源：3000家_500专属_可重算补齐.csv，源列 专精特新认定年度）',
    '认定文号': '认定文号（来源：3000家_500专属_可重算补齐.csv，源列 认定文号）',
    '专精特新有效期': '专精特新有效期（来源：3000家_500专属_可重算补齐.csv，源列 专精特新有效期）',
    '复核提示': '复核提示（来源：3000家_500专属_可重算补齐.csv，源列 复核提示）',
    '资质组合(合并口径)': '资质组合(合并口径)（来源：3000家_500专属_可重算补齐.csv，源列 资质组合(合并口径)）',
    'QCC_登记机关': 'QCC_登记机关（来源：3000家_500专属_可重算补齐.csv，源列 QCC_登记机关）',
    'QCC_企业地址': 'QCC_企业地址（来源：3000家_500专属_可重算补齐.csv，源列 QCC_企业地址）',
    'QCC_企业简介': 'QCC_企业简介（来源：3000家_500专属_可重算补齐.csv，源列 QCC_企业简介）',
    'QCC_注册资本币种': 'QCC_注册资本币种（来源：3000家_500专属_可重算补齐.csv，源列 QCC_注册资本币种）',
    'QCC_注册资本_万元': 'QCC_注册资本_万元（来源：3000家_500专属_可重算补齐.csv，源列 QCC_注册资本_万元）',
    'QCC_国标行业门类': 'QCC_国标行业门类（来源：3000家_500专属_可重算补齐.csv，源列 QCC_国标行业门类）',
    'QCC_企查查行业小类': 'QCC_企查查行业小类（来源：3000家_500专属_可重算补齐.csv，源列 QCC_企查查行业小类）',
    'QCC_匹配方式': 'QCC_匹配方式（来源：3000家_500专属_可重算补齐.csv，源列 QCC_匹配方式）',
    'QCC_营业收入原文': 'QCC_营业收入原文（来源：3000家_500专属_可重算补齐.csv，源列 QCC_营业收入原文）',
    'QCC_营业收入_万元': 'QCC_营业收入_万元（来源：3000家_500专属_可重算补齐.csv，源列 QCC_营业收入_万元）',
    'QCC_营业收入_年报年': 'QCC_营业收入_年报年（来源：3000家_500专属_可重算补齐.csv，源列 QCC_营业收入_年报年）',
    '发明人数_企查查明细': '企查查专利明细拆分发明人后的去重人数（备选；主表发明人数为原技术特征口径）',
    '工商融资_是否发生': '是否有融资/资本事件（窗口 2020-01-01~2025-12-31）',
    '工商融资_事件类型': '增资 / 新增机构股东 / 上市 / 组合',
    '工商融资_轮次数': '轮次（同日合并计 1 轮）',
    '工商融资_首次事件日': '首次事件日',
    '工商融资_末次事件日': '末次事件日',
    '工商融资_事件跨度月': '自 2020-01 至首次事件的月数（删失=72）',
    '工商融资_累计净增万元': '累计注册资本净增（万元，下界）',
    '工商融资_单轮最大万元': '单轮最大增资额',
    '工商融资_金额可解析占比': '可解析金额事件占比',
    '工商融资_平均间隔月': '相邻轮次间隔均值（月）',
    '工商融资_最短间隔月': '最短间隔',
    '工商融资_最长间隔月': '最长间隔',
    '工商融资_参与机构数': '参与机构数',
    '工商融资_最高机构级别': 'A/B/C/D',
    '工商融资_级别分值': 'A=4,B=3,C=2,D=1',
    '工商融资_最高级别机构': '最高级别机构名',
    '工商融资_参与机构名单': '机构名单',
    '工商融资_是否上市': '是否出现上市类变更',
    '行政处罚条数': '企查查行政处罚条数（替代 500 家信用浙江口径的「行政管理条数」）',
    '罚款金额合计_元': '罚款合计（元）',
    '首次处罚日': '首次处罚日（来源：3000家_行政处罚汇总.csv，源列 首次处罚日）',
    '末次处罚日': '末次处罚日（来源：3000家_行政处罚汇总.csv，源列 末次处罚日）',
    'CC_as_of_year': '采集窗口口径的 as_of（已与统一 as_of 一致，32 户已重采）',
    'CC条数': '引用文献去重条数（Top-20 截断）',
    'CC总次数': '引用频次合计',
    'CC窗口专利数': '窗口内专利件数（FilterStat HitCount）',
    '引用样例': '前 3 条引用文献号',
    'IPC窗口_小类数': '窗口内 IPC 小类数（4位）',
    'IPC窗口_小类熵': '窗口内小类熵',
    'IPC窗口_部数': 'IPC 部数',
    'IPC窗口_大组数': 'IPC 大组数',
    'IPC窗口_查询专利数': '窗口内专利数（专利之星 HitCount）',
    'qual_rank_w': '窗口内最高资质等级（1 tech_sme..4 little_giant）',
    'qual_rank_delta_w': '窗口内资质等级提升',
    'qual_upgrade_cum_w': '累计升级次数',
    'qual_first_year': '首次资质年',
    'qual_first_rank': '首次资质等级',
    'qual_type_count': '资质类型数',
    'qual_sequence': '资质序列',
    'investor_prestige_w': '投资机构声望（窗口内）',
    'patent_cagr': '专利 CAGR',
    'inventor_cagr_w': '发明人 CAGR（窗口）',
    'trademark_cagr_w': '商标 CAGR（窗口）',
    'n_inventor_window': '窗口内发明人数',
    'n_trademark_window': '窗口内商标数',
    '窗口内专利数': '申请年<=as_of 的企查查专利数',
    '窗口内发明数': '窗口内发明数',
    '窗口内发明占比': '窗口内发明/窗口内专利',
    '窗口内授权数': '窗口内授权数（授权年<=as_of）',
    '窗口内授权率': '授权数/专利数',
    'rev_cagr_全区间': 'A股营收 CAGR（全区间）',
    'rev_cagr_近3年': 'A股营收 CAGR（2021-2025）',
    'emp_cagr_全区间': 'A股员工 CAGR',
    '营收年度数': '营收年度数',
    '员工年度数': '员工年度数',
    '名单命中年度': '高企名单命中年度',
    'cohort': '观测队列',
    'label': '标签（1=断档 0=续存 NA=不可标注）',
    'label含义': '标签含义',
}
