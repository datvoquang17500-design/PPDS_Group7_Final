-- Independent check of the dashboard numbers: South Korea music in Vietnam, 2025
-- Expected (dashboard): market size 150, artist-country listeners 114 (reach 76.0 %), qualified 68 (rate 59.6 %), 1,003 streams, Pop 841 (83.8 %), peak month Jul (185), peak day 2025-06-06 (15)

-- 1) Market size (any music), artist-country listeners (>= 1 KOR stream) and qualified listeners (>= 8 KOR streams), VNM 2025
SELECT
  (SELECT COUNT(*) FROM (
     SELECT s.listener_id FROM Streaming s
     JOIN Listener l ON s.listener_id = l.listener_id
     JOIN Song so ON s.song_id = so.song_id JOIN Artist a ON so.artist_id = a.artist_id
     WHERE l.country_code = 'VNM' AND a.country_code = 'KOR' AND substr(s.stream_start,1,4) = '2025'
     GROUP BY s.listener_id HAVING COUNT(*) >= 8)) AS qualified,
  (SELECT COUNT(DISTINCT s.listener_id) FROM Streaming s JOIN Listener l ON s.listener_id = l.listener_id
     JOIN Song so ON s.song_id = so.song_id JOIN Artist a ON so.artist_id = a.artist_id
     WHERE l.country_code = 'VNM' AND a.country_code = 'KOR' AND substr(s.stream_start,1,4) = '2025') AS artist_country_listeners,
  (SELECT COUNT(DISTINCT s.listener_id) FROM Streaming s JOIN Listener l ON s.listener_id = l.listener_id
     WHERE l.country_code = 'VNM' AND substr(s.stream_start,1,4) = '2025') AS market_size;

-- 2) Genre share (share of STREAMS)
SELECT so.genre, COUNT(*) AS streams,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS share_pct
FROM Streaming s JOIN Listener l ON s.listener_id = l.listener_id
JOIN Song so ON s.song_id = so.song_id JOIN Artist a ON so.artist_id = a.artist_id
WHERE l.country_code = 'VNM' AND a.country_code = 'KOR' AND substr(s.stream_start,1,4) = '2025'
GROUP BY so.genre ORDER BY streams DESC;

-- 3) Monthly streams + unique listeners
SELECT substr(s.stream_start,1,7) AS month, COUNT(*) AS streams, COUNT(DISTINCT s.listener_id) AS unique_listeners
FROM Streaming s JOIN Listener l ON s.listener_id = l.listener_id
JOIN Song so ON s.song_id = so.song_id JOIN Artist a ON so.artist_id = a.artist_id
WHERE l.country_code = 'VNM' AND a.country_code = 'KOR' AND substr(s.stream_start,1,4) = '2025'
GROUP BY month ORDER BY streams DESC LIMIT 3;

-- 4) Peak day
SELECT substr(s.stream_start,1,10) AS day, COUNT(*) AS streams
FROM Streaming s JOIN Listener l ON s.listener_id = l.listener_id
JOIN Song so ON s.song_id = so.song_id JOIN Artist a ON so.artist_id = a.artist_id
WHERE l.country_code = 'VNM' AND a.country_code = 'KOR' AND substr(s.stream_start,1,4) = '2025'
GROUP BY day ORDER BY streams DESC, day LIMIT 3;
