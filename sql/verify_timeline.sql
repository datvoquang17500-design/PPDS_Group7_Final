-- Check the timeline (South Korea music, Vietnam, monthly 2025)
-- Listeners line: unique listeners with at least 1 stream in each month
SELECT substr(s.stream_start, 1, 7) AS month, COUNT(DISTINCT s.listener_id) AS listeners
FROM Streaming s
JOIN Listener l ON s.listener_id = l.listener_id
JOIN Song so    ON s.song_id     = so.song_id
JOIN Artist a   ON so.artist_id  = a.artist_id
WHERE a.country_code = 'KOR' AND l.country_code = 'VNM' AND s.stream_start LIKE '2025-%'
GROUP BY month
ORDER BY month;

-- Fans line at the end of June 2025: listeners with 8+ streams from Jan 2024 up to 30 June 2025
SELECT COUNT(*) AS fans_end_of_june_2025 FROM (
  SELECT s.listener_id
  FROM Streaming s
  JOIN Listener l ON s.listener_id = l.listener_id
  JOIN Song so    ON s.song_id     = so.song_id
  JOIN Artist a   ON so.artist_id  = a.artist_id
  WHERE a.country_code = 'KOR' AND l.country_code = 'VNM' AND s.stream_start < '2025-07-01'
  GROUP BY s.listener_id
  HAVING COUNT(*) >= 8);
