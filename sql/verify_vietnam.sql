-- Check one value on screen: % fans of South Korean music in Vietnam (dashboard shows 58.7%, 88/150). Fan = 8+ streams
WITH per_listener AS (
  SELECT l.listener_id, COUNT(*) AS kor_streams
  FROM Streaming s
  JOIN Listener l ON s.listener_id = l.listener_id
  JOIN Song so    ON s.song_id     = so.song_id
  JOIN Artist a   ON so.artist_id  = a.artist_id
  WHERE l.country_code = 'VNM' AND a.country_code = 'KOR'
  GROUP BY l.listener_id
)
SELECT
  (SELECT COUNT(*) FROM per_listener WHERE kor_streams >= 8)            AS fans,
  (SELECT COUNT(*) FROM Listener WHERE country_code = 'VNM')             AS listeners,
  ROUND(100.0 * (SELECT COUNT(*) FROM per_listener WHERE kor_streams >= 8)
        / (SELECT COUNT(*) FROM Listener WHERE country_code = 'VNM'), 1) AS fan_pct;
