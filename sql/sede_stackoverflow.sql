-- Stack Exchange Data Explorer (SEDE) Query for Stack Overflow
-- Run at: https://data.stackexchange.com/stackoverflow/query/new
-- Replicates Shahin et al. (2021) §3.2.1: posts with *DevOps* AND (*architect* OR *microservice*) tags

SELECT
    p.Id,
    p.Title,
    p.Tags,
    p.CreationDate,
    p.ViewCount,
    p.Score,
    p.AnswerCount,
    p.CommentCount,
    p.FavoriteCount,
    p.AcceptedAnswerId,
    a.CreationDate AS AcceptedAnswerDate,
    DATEDIFF(minute, p.CreationDate, a.CreationDate) / 60.0 AS SpanHours
FROM Posts p
LEFT JOIN Posts a ON p.AcceptedAnswerId = a.Id
WHERE p.PostTypeId = 1
  AND p.Tags LIKE '%devops%'
  AND (p.Tags LIKE '%architect%' OR p.Tags LIKE '%microservice%')
  AND p.CreationDate <= '2021-06-30'
ORDER BY p.ViewCount DESC;
