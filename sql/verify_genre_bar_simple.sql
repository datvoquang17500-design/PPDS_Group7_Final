-- Test Rika's genre bar chart (1 layer, no link to the map yet)

-- Test A: streams by genre, ALL data (no filter)
SELECT so.genre,
       COUNT(*) AS streams,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
FROM Streaming s
JOIN Song so ON s.song_id = so.song_id
GROUP BY so.genre
ORDER BY streams DESC;

-- Test B: number of songs by genre (if the chart counts songs, not streams)
SELECT genre, COUNT(*) AS songs
FROM Song
GROUP BY genre
ORDER BY songs DESC;

-- Test C: total streams (must equal the sum of the bars in Test A)
SELECT COUNT(*) AS total_streams FROM Streaming;
