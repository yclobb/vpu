while curl -s http://127.0.0.1:9412/json >/dev/null; do
  netstat -ano | grep -q "127.0.0.1:9413 .*LISTENING" || (node cdp.mjs 9412 9413 &)
  sleep 4
done
