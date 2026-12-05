# RQ2 复现实验结果汇总报告

- **数据抓取时间（UTC）**：`2026-12-05T11:05:43.658617+00:00`
- **API 总调用次数**：`41`
- **历史复现截止日期**：`2021-06-30`（对齐原论文 2021 年 6 月数据窗口）
- **DevOps SE 发现的匹配标签**：`architecture, microservices`

## 一、核心复现结果对比（对应报告 4.6 节）

| 实验 / 指标 | 原文报告值（Table 4 / Table 5） | 复现值（<=2021-06 快照） | 绝对偏差 / 相对偏差 | 复现中位数（扩展验证 B） |
| :--- | :---: | :---: | :---: | :---: |
| 原始检索帖子数（SO + DevOps SE） | 132（SO 65 + DevOps SE 67） | 133（SO 65 + DevOps SE 68） | +1（+0.8%） | — |
| 整体平均浏览量（Avg. Views） | 725.79 | 1854.65 | +1128.86（+155.5%） | **562.0**（均值/中位数=3.30x） |
| 整体平均得分（Avg. Scores） | 3.00 | 3.35 | +0.35（+11.8%） | 1.0 |
| 无采纳答案比例（% No Accepted） | 49.60% | 52.63% | +3.03 pp | — |
| 平均采纳耗时（Span, hours） | 195.75 | 255.56 | +59.81（+30.6%） | **17.31**（均值/中位数=14.77x） |
| 相对难度比率（PD） | 0.31 | 0.084 | -0.226 | — |

### 11 组分类排名相关性（Spearman 秩相关）
- **各组帖子数分布**：$\rho = 0.302$ ($p = 0.3666$)
- **各组流行度（Avg. Views）**：$\rho = 0.282$ ($p = 0.4011$)
- **各组难度（% No Accepted Answer）**：$\rho = 0.313$ ($p = 0.3480$)

## 二、11 组详细对比表

| Group                                                  |   Paper_Posts |   Rep_Posts |   Paper_AvgViews |   Rep_AvgViews |   Rep_MedViews |   Paper_AvgScore |   Rep_AvgScore |   Paper_NoAccPct |   Rep_NoAccPct |   Paper_SpanH |   Rep_AvgSpanH |   Rep_MedSpanH |   Paper_PD |   Rep_PD |
|:-------------------------------------------------------|--------------:|------------:|-----------------:|---------------:|---------------:|-----------------:|---------------:|-----------------:|---------------:|--------------:|---------------:|---------------:|-----------:|---------:|
| Configuration                                          |            29 |          13 |           835    |        1736.46 |          681   |             2.41 |           2.62 |            58.62 |          69.23 |         58.27 |          68.38 |          48.03 |       0.15 |    0.097 |
| The Complexity of (Micro) Services at the Design Level |            20 |          99 |           496.2  |        1265.05 |          560   |             2.05 |           2.85 |            50    |          56.57 |         17.75 |         255.26 |          21.67 |       0.36 |    0.125 |
| Security                                               |            11 |          10 |           462.09 |         986.2  |          607.5 |             3.18 |           2.1  |            72.73 |          60    |         10.66 |          31.05 |          15.94 |       0.31 |    0.162 |
| Container                                              |            11 |          59 |           368.45 |        1359.39 |          513   |             1.18 |           2.64 |            36.36 |          55.93 |       1259.49 |         115.98 |           7.96 |       0.3  |    0.111 |
| Availability and Scalability of Services               |             8 |          21 |          2280.37 |        1016.05 |          560   |             7.12 |           2.67 |            25    |          57.14 |        182.26 |         919.24 |           1.51 |       0.07 |    0.15  |
| Logging and Monitoring                                 |             7 |          15 |           256.57 |         854    |          513   |             4    |           2.73 |            42.86 |          66.67 |        398.6  |         318.91 |          39.9  |       0.56 |    0.203 |
| Deployment                                             |             6 |          25 |           420.5  |        1963.52 |          560   |             2    |           2.8  |           100    |          60    |        nan    |          68.56 |          14.17 |       0.24 |    0.084 |
| Setup and Architect DevOps Pipelines                   |             6 |          20 |          1027    |        2012.9  |          966.5 |             2    |           2.7  |            50    |          55    |          1.02 |          24.32 |           5.67 |       0.16 |    0.084 |
| Test                                                   |             5 |           8 |          1266.8  |        4834.62 |         2925   |             4    |           7.62 |            60    |          25    |          1.48 |         452.46 |           3.41 |       0.14 |    0.039 |
| Database                                               |             4 |          24 |           332    |        2322.04 |          382   |             3.25 |           4.12 |            25    |          54.17 |         27.37 |         348.05 |          10.71 |       0.53 |    0.059 |
| Staging and Production                                 |             4 |           9 |           238.75 |        1157.56 |          494   |             1.75 |           2.78 |            25    |          55.56 |          0.62 |         122.93 |           3.15 |       0.63 |    0.163 |

## 三、19 篇原文引用帖子逐篇核验（Footnote 17–35）

|   Footnote | Site           |   PostID | Paper_Group                                            | CreationDate   |   Views |   Score |   Answers | HasAccepted   |   SpanHours | Paper_Claims                                           |
|-----------:|:---------------|---------:|:-------------------------------------------------------|:---------------|--------:|--------:|----------:|:--------------|------------:|:-------------------------------------------------------|
|         17 | DevOps SE      |     3498 | Configuration                                          | 2018-03-01     |   14061 |       4 |         1 | True          |        0.52 | 8000 views                                             |
|         18 | DevOps SE      |      105 | Configuration                                          | 2017-02-28     |     369 |       8 |         1 | False         |      nan    | Ansible + runit jar config                             |
|         19 | Stack Overflow | 38440876 | The Complexity of (Micro) Services at the Design Level | 2016-07-18     |   17154 |      10 |         4 | False         |      nan    | Highest viewed in group                                |
|         20 | DevOps SE      |     2320 | The Complexity of (Micro) Services at the Design Level | 2017-10-14     |     669 |      10 |         3 | False         |      nan    | Most favorite in group                                 |
|         21 | Stack Overflow | 56696750 | The Complexity of (Micro) Services at the Design Level | 2019-06-21     |     601 |       1 |         1 | True          |        5.67 | Synchronizing microservices versions                   |
|         22 | DevOps SE      |     2105 | Security                                               | 2017-09-21     |    4743 |      11 |         2 | True          |        0.13 | Jenkins Master vs Slave security                       |
|         23 | Stack Overflow | 55281504 | Security                                               | 2019-03-21     |    2962 |       2 |         2 | False         |      nan    | 2000 views                                             |
|         24 | Stack Overflow | 34938674 | Container                                              | 2016-01-22     |    3590 |       2 |         1 | False         |      nan    | Highest viewed in group                                |
|         25 | DevOps SE      |     2157 | Container                                              | 2017-09-26     |    3097 |       8 |         2 | True          |        0.99 | Highest scored on DevOps SE                            |
|         26 | DevOps SE      |      711 | Availability and Scalability of Services               | 2017-03-29     |   41553 |      52 |         3 | True          |       33.99 | 16000 views, 17 favorites, 40 score                    |
|         27 | DevOps SE      |     2779 | Availability and Scalability of Services               | 2017-12-04     |     707 |       3 |         1 | True          |     1054.74 | Azure Service Fabric availability                      |
|         28 | Stack Overflow | 48134800 | Availability and Scalability of Services               | 2018-01-07     |    1073 |       4 |         2 | True          |        0.53 | Scalability & HA with/without Docker                   |
|         29 | DevOps SE      |     1195 | Logging and Monitoring                                 | 2017-05-18     |    1318 |       7 |         2 | True          |       39.9  | Monitoring microservice inside Docker                  |
|         30 | DevOps SE      |     8952 | Deployment                                             | 2019-08-21     |     205 |       1 |         1 | False         |      nan    | Tracking deployed microservice instances               |
|         31 | DevOps SE      |     2542 | Setup and Architect DevOps Pipelines                   | 2017-11-13     |    6961 |       8 |         1 | True          |        1.21 | 5000 views, 5 favorites, 7 scores (also cited in Test) |
|         32 | DevOps SE      |      731 | Test                                                   | 2017-03-30     |    1124 |       8 |         3 | False         |      nan    | Highest scored in Test group                           |
|         33 | Stack Overflow | 54535981 | Database                                               | 2019-02-05     |    2432 |       1 |         1 | True          |       27.37 | Highest viewed on SO in Database                       |
|         34 | DevOps SE      |     4058 | Database                                               | 2018-05-04     |     389 |       7 |         2 | False         |      nan    | Read-only DB inside Docker containers                  |
|         35 | Stack Overflow | 54837671 | Staging and Production                                 | 2019-02-23     |    1957 |       7 |         4 | False         |      nan    | Highest views/favorites/scores in group                |

## 四、扩展验证结果（对应报告 4.8 节）

- **扩展验证 A（时间演化）**：2021-06-30 之后新增帖子 **48** 篇（SO 38 篇，DevOps SE 10 篇），无采纳答案比例从历史期的 **52.63%** 变化为新时期的 **70.83%**。
- **扩展验证 B（均值 vs 中位数稳健性）**：在历史复现集中，浏览量均值（1854.7）是中位数（562.0）的 **3.30 倍**；采纳耗时均值（255.6 小时）是中位数（17.31 小时）的 **14.77 倍**，定量证实了原论文仅用算术均值排序存在严重极值扭曲。
- **扩展验证 C（标签窄化敏感性）**：详见下表与 `fig4_tag_sensitivity.png`：

| label                                              | tagged                              |   count_up_to_2021_06_30 |   count_all_time |
|:---------------------------------------------------|:------------------------------------|-------------------------:|-----------------:|
| Paper baseline: devops + architecture              | devops;architecture                 |                       25 |               42 |
| Paper baseline: devops + microservices             | devops;microservices                |                       30 |               50 |
| Paper baseline: azure-devops + architecture        | azure-devops;architecture           |                        6 |                9 |
| Paper baseline: azure-devops + microservices       | azure-devops;microservices          |                        7 |               10 |
| Omitted tag: kubernetes + architecture             | kubernetes;architecture             |                       41 |               72 |
| Omitted tag: docker + architecture                 | docker;architecture                 |                       69 |               92 |
| Omitted tag: continuous-integration + architecture | continuous-integration;architecture |                       11 |               14 |
| Omitted tag: continuous-delivery + architecture    | continuous-delivery;architecture    |                        0 |                0 |
| Omitted tag: kubernetes + microservices            | kubernetes;microservices            |                      363 |              549 |
| Omitted tag: docker + microservices                | docker;microservices                |                      571 |              769 |
| Omitted tag: terraform + architecture              | terraform;architecture              |                        1 |                5 |