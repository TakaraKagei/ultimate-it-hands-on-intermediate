#!/usr/bin/env bash
# 練習用の認証局（CA）と、サーバーの証明書を作る（読んで、動かして使う）。
# ここで作る鍵は、このパソコンの練習だけに使う。本物のサーバーに使わない・Gitに入れない。
#
# 使い方: ./make_certs.sh [作るフォルダ（なければ certs）]
set -euo pipefail

out=${1:-certs}
mkdir -p "$out"
cd "$out"

cat > ca.cnf <<'CNF'
[req]
distinguished_name = dn
prompt = no
x509_extensions = v3_ca
[dn]
CN = Komorebi Practice CA
[v3_ca]
basicConstraints = critical, CA:TRUE
keyUsage = critical, keyCertSign, cRLSign
subjectKeyIdentifier = hash
CNF

# 1. 練習用の認証局（30日）
openssl req -x509 -new -newkey rsa:2048 -nodes -keyout ca.key -out ca.crt -days 30 -config ca.cnf 2>/dev/null

# 2. サーバーの証明書を、認証局の鍵で署名して作る
issue() {
  local name=$1 days=$2 san=$3
  cat > "$name.ext" <<EXT
basicConstraints = CA:FALSE
keyUsage = critical, digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = $san
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid
EXT
  local cn=${san#DNS:}
  cn=${cn%%,*}
  openssl req -new -newkey rsa:2048 -nodes -keyout "$name.key" -out "$name.csr" -subj "/CN=$cn" 2>/dev/null
  openssl x509 -req -in "$name.csr" -CA ca.crt -CAkey ca.key -CAcreateserial -out "$name.crt" -days "$days" -extfile "$name.ext" 2>/dev/null
  rm -f "$name.csr" "$name.ext"
}
issue server 90 "DNS:reserve.komorebi-coffee.example,DNS:localhost,IP:127.0.0.1"
issue short 10 "DNS:localhost,IP:127.0.0.1"
issue wronghost 90 "DNS:shop.example"

# 3. 認証局を使わない、自分で署名しただけの証明書（自己署名）
cat > self.cnf <<'CNF'
[req]
distinguished_name = dn
prompt = no
x509_extensions = v3
[dn]
CN = localhost
[v3]
subjectAltName = DNS:localhost,IP:127.0.0.1
CNF
openssl req -x509 -new -newkey rsa:2048 -nodes -keyout selfsigned.key -out selfsigned.crt -days 90 -config self.cnf 2>/dev/null
rm -f ca.cnf self.cnf ca.srl

ls
