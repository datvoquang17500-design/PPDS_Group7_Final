-- Test Rika's genre bar chart (What view)
-- Change the two values below to match what is selected on the dashboard:
--   artist country X = 'KOR'   listener country C = 'VNM'

-- Test 1: count + % of streams by genre (the bars)
SELECT so.genre,
       COUNT(*) AS streams,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
FROM Streaming s
JOIN Listener l ON s.listener_id = l.listener_id
JOIN Song so    ON s.song_id     = so.song_id
JOIN Artist a   ON so.artist_id  = a.artist_id
WHERE a.country_code = 'KOR' AND l.country_code = 'VNM'
GROUP BY so.genre
ORDER BY streams DESC;

-- Test 2: total streams (must equal the sum of the bars, and % must add up to 100)
SELECT COUNT(*) AS total_streams
FROM Streaming s
JOIN Listener l ON s.listener_id = l.listener_id
JOIN Song so    ON s.song_id     = so.song_id
JOIN Artist a   ON so.artist_id  = a.artist_id
WHERE a.country_code = 'KOR' AND l.country_code = 'VNM';

-- Test 3: global benchmark (same artist country, ALL listener countries)
SELECT so.genre,
       COUNT(*) AS streams,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS global_pct
FROM Streaming s
JOIN Song so  ON s.song_id    = so.song_id
JOIN Artist a ON so.artist_id = a.artist_id
WHERE a.country_code = 'KOR'
GROUP BY so.genre
ORDER BY streams DESC;
