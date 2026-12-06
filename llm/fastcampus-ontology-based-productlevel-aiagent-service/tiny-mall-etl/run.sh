

while IFS= read -r line; do
  uv run python etl.py -1  -u --with-images "$line"
done < laptop.txt
