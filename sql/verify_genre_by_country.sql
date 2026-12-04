-- Test Rika's genre bar chart: streams by genre, grouped by listener country
-- (all artist countries, no link to the map)

-- Test 1: one listener country (change 'VNM' to the country shown on the chart)
SELECT so.genre,
       COUNT(*) AS streams,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
FROM Streaming s
JOIN Listener l ON s.listener_id = l.listener_id
JOIN Song so    ON s.song_id     = so.song_id
WHERE l.country_code = 'VNM'
GROUP BY so.genre
ORDER BY streams DESC;

-- Test 2: every country x genre (the full table behind the chart)
SELECT l.country_code, so.genre,
       COUNT(*) AS streams,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY l.country_code), 1) AS pct
FROM Streaming s
JOIN Listener l ON s.listener_id = l.listener_id
JOIN Song so    ON s.song_id     = so.song_id
GROUP BY l.country_code, so.genre
ORDER BY l.country_code, streams DESC;

-- Test 3: top genre of each country
SELECT country_code, genre AS top_genre, streams FROM (
  SELECT l.country_code, so.genre, COUNT(*) AS streams,
         RANK() OVER (PARTITION BY l.country_code ORDER BY COUNT(*) DESC) AS rk
  FROM Streaming s
  JOIN Listener l ON s.listener_id = l.listener_id
  JOIN Song so    ON s.song_id     = so.song_id
  GROUP BY l.country_code, so.genre)
WHERE rk = 1
ORDER BY country_code;
