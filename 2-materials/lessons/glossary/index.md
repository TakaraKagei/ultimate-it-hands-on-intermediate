# 用語辞典

中級編の各レッスンの「覚えておく言葉」をまとめたページです。詳しい説明は、「学ぶページ」のレッスンで確認しましょう。

- <span class="term-star">★</span> 説明できる：自分の言葉で説明できるようにする用語
- ☆ 聞いたことがある：名前と大まかな位置づけが分かればよい用語

このページは `tools/build_glossary.py` で自動で作っています。直接編集せず、各レッスンの表を直してください。

## 00 中級の始め方

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>開発環境 | プログラムを書いて動かすための、道具と設定のまとまり | [中級の道具をそろえよう](../intermediate/00-start/02-tools.md) |
| <span class="term-star">★</span>Docker Compose | いくつものコンテナを、1つの設定ファイルでまとめて動かす道具 | [中級の道具をそろえよう](../intermediate/00-start/02-tools.md) |
| ☆upstream | Forkの元になった、公開元のリポジトリ | [中級の道具をそろえよう](../intermediate/00-start/02-tools.md) |

## 01 コンピュータ

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>キャッシュ（Cache） | 一度読んだデータを、速く取り出せる場所に置いておく仕組み | [キャッシュとメモリの階層](../intermediate/01-comp/01-cache.md) |
| <span class="term-star">★</span>メモリの階層（Memory hierarchy） | 速くて小さい場所から、遅くて大きい場所までの並び | [キャッシュとメモリの階層](../intermediate/01-comp/01-cache.md) |
| <span class="term-star">★</span>ヒット率（Hit rate） | キャッシュから取り出せた割合 | [キャッシュとメモリの階層](../intermediate/01-comp/01-cache.md) |
| ☆TTL（Time To Live） | キャッシュに入れたものを使える時間 | [キャッシュとメモリの階層](../intermediate/01-comp/01-cache.md) |
| ☆LRU | いちばん長く使われていないものから追い出す決まり | [キャッシュとメモリの階層](../intermediate/01-comp/01-cache.md) |
| ☆スワップ（Swap） | メモリが足りないとき、中身の一部をディスクに逃がすこと | [キャッシュとメモリの階層](../intermediate/01-comp/01-cache.md) |
| <span class="term-star">★</span>16進数（Hexadecimal） | 0〜9とA〜Fの16種類で数を表す方法。2進数の4けたが1文字になる | [16進数と数の表し方](../intermediate/01-comp/02-numbers.md) |
| <span class="term-star">★</span>2の補数（Two's complement） | 負の数を表す決まり。後ろ半分を負の数として読む | [16進数と数の表し方](../intermediate/01-comp/02-numbers.md) |
| <span class="term-star">★</span>浮動小数点数（Floating-point number） | 符号・指数・仮数で小数を表す方法。誤差が出ることがある | [16進数と数の表し方](../intermediate/01-comp/02-numbers.md) |
| ☆ビットフラグ（Bit flag） | 1ビットずつに、オン・オフの意味を持たせたもの | [16進数と数の表し方](../intermediate/01-comp/02-numbers.md) |
| ☆エンディアン（Endianness） | 数をバイトに分けたとき、どちらのバイトを先に並べるか | [16進数と数の表し方](../intermediate/01-comp/02-numbers.md) |
| <span class="term-star">★</span>改行コード（Newline） | 行の終わりを表すバイト。LF・CRLF・CRがある | [改行コードと文字コードの調査](../intermediate/01-comp/03-encoding.md) |
| <span class="term-star">★</span>BOM（Byte Order Mark） | ファイルの先頭に付ける目印。UTF-8では`EF BB BF` | [改行コードと文字コードの調査](../intermediate/01-comp/03-encoding.md) |
| <span class="term-star">★</span>文字コードの推測（Encoding detection） | 読めるかどうかで、文字コードを推し量ること。外れることがある | [改行コードと文字コードの調査](../intermediate/01-comp/03-encoding.md) |
| ☆cp932 | Windowsの日本語の文字コード。Shift_JISに文字を足したもの | [改行コードと文字コードの調査](../intermediate/01-comp/03-encoding.md) |
| ☆`UnicodeDecodeError` | 選んだ文字コードの規則に合わないバイトがあったときのエラー | [改行コードと文字コードの調査](../intermediate/01-comp/03-encoding.md) |

## 02 OSとLinux

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>パイプ（Pipe） | 縦棒の記号で、前のコマンドの出力を、次のコマンドの入力にすること | [探す・つなぐ・自動化する](../intermediate/02-os/01-shell.md) |
| <span class="term-star">★</span>シェルスクリプト（Shell script） | コマンドの手順を、ファイルにまとめたもの | [探す・つなぐ・自動化する](../intermediate/02-os/01-shell.md) |
| <span class="term-star">★</span>終了コード（Exit status） | コマンドが終わったときに返す数。0が成功 | [探す・つなぐ・自動化する](../intermediate/02-os/01-shell.md) |
| ☆標準エラー（Standard error） | エラーのメッセージを出す、出力とは別の出口 | [探す・つなぐ・自動化する](../intermediate/02-os/01-shell.md) |
| ☆`set -euo pipefail` | 失敗や打ち間違いで止まるようにする、スクリプトの安全の設定 | [探す・つなぐ・自動化する](../intermediate/02-os/01-shell.md) |
| ☆ShellCheck | シェルスクリプトの間違いやすいところを教えてくれる道具 | [探す・つなぐ・自動化する](../intermediate/02-os/01-shell.md) |
| <span class="term-star">★</span>所有者・グループ・その他（Owner / Group / Others） | 権限を決める3つの相手。当てはまるのは1つだけ | [ユーザーと権限の設計](../intermediate/02-os/02-permissions.md) |
| <span class="term-star">★</span>数字の権限（Octal mode） | `r`=4・`w`=2・`x`=1を足して、3けたで表したもの | [ユーザーと権限の設計](../intermediate/02-os/02-permissions.md) |
| <span class="term-star">★</span>最小権限（Least privilege） | 必要なことだけをできるようにする考え方 | [ユーザーと権限の設計](../intermediate/02-os/02-permissions.md) |
| ☆グループ（Group） | 役割ごとに、ユーザーをまとめたもの | [ユーザーと権限の設計](../intermediate/02-os/02-permissions.md) |
| ☆サービス用のユーザー（Service account） | 人ではなく、アプリを動かすためのユーザー | [ユーザーと権限の設計](../intermediate/02-os/02-permissions.md) |
| ☆`chown` | ファイルの所有者とグループを変えるコマンド | [ユーザーと権限の設計](../intermediate/02-os/02-permissions.md) |
| <span class="term-star">★</span>systemd | 多くのLinuxで、起動とサービスを管理するしくみ | [サービスとログの管理](../intermediate/02-os/03-systemd.md) |
| <span class="term-star">★</span>ユニットファイル（Unit file） | サービスの動かし方を書いた、systemdへの指示書 | [サービスとログの管理](../intermediate/02-os/03-systemd.md) |
| <span class="term-star">★</span>ジャーナル（Journal） | systemdが集めたログ。`journalctl`で読む | [サービスとログの管理](../intermediate/02-os/03-systemd.md) |
| ☆`systemctl enable` | 起動のときに、サービスが動くようにする | [サービスとログの管理](../intermediate/02-os/03-systemd.md) |
| ☆`Restart=` | サービスが止まったとき、起動し直すかを決める | [サービスとログの管理](../intermediate/02-os/03-systemd.md) |
| ☆`StartLimitBurst=` | 決めた時間の中で、起動してよい回数 | [サービスとログの管理](../intermediate/02-os/03-systemd.md) |

## 03 ネットワーク

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>サブネットマスク（Subnet mask） | アドレスのどこまでがネットワークかを表す数。`/26`のようにも書く | [サブネットとルーティング](../intermediate/03-net/01-subnet.md) |
| <span class="term-star">★</span>デフォルトゲートウェイ（Default gateway） | 自分のサブネットの外へ送るときに預けるルーター | [サブネットとルーティング](../intermediate/03-net/01-subnet.md) |
| <span class="term-star">★</span>最長一致（Longest prefix match） | 合う経路のうち、いちばん細かいものを選ぶ決まり | [サブネットとルーティング](../intermediate/03-net/01-subnet.md) |
| ☆ブロードキャストアドレス（Broadcast address） | サブネットの全員あてのアドレス。ホストの部分が全部1 | [サブネットとルーティング](../intermediate/03-net/01-subnet.md) |
| ☆デフォルトルート（Default route） | どれにも合わないときの経路。`0.0.0.0/0` | [サブネットとルーティング](../intermediate/03-net/01-subnet.md) |
| ☆VLAN | 1つの機械の上で、ネットワークを分ける仕組み | [サブネットとルーティング](../intermediate/03-net/01-subnet.md) |
| <span class="term-star">★</span>DNSレコード（Resource record） | 名前について、DNSに登録しておく情報。種類ごとに意味が違う | [DNSのレコード](../intermediate/03-net/02-dns.md) |
| <span class="term-star">★</span>権威サーバー（Authoritative server） | そのドメインの答えを、持ち主から任されているサーバー | [DNSのレコード](../intermediate/03-net/02-dns.md) |
| ☆リゾルバ（Resolver） | 利用者のかわりに、権威サーバーへ聞きに行き、答えを覚えておく係 | [DNSのレコード](../intermediate/03-net/02-dns.md) |
| ☆ゾーンファイル（Zone file） | 1つのドメインのレコードを、まとめて書いたファイル | [DNSのレコード](../intermediate/03-net/02-dns.md) |
| ☆NXDOMAIN | 「その名前はない」という答え | [DNSのレコード](../intermediate/03-net/02-dns.md) |
| <span class="term-star">★</span>3ウェイハンドシェイク（3-way handshake） | SYN・SYN＋ACK・ACKの3回のやりとりで、接続を始めること | [TCPの接続と切断](../intermediate/03-net/03-tcp.md) |
| <span class="term-star">★</span>RST（Reset） | 接続を、すぐに打ち切る印。断るときや、強制的に切るときに使う | [TCPの接続と切断](../intermediate/03-net/03-tcp.md) |
| <span class="term-star">★</span>アイドルタイムアウト（Idle timeout） | 何も流れない接続を、一定の時間で切る決まり | [TCPの接続と切断](../intermediate/03-net/03-tcp.md) |
| ☆FIN | 「もう送るものはない」と伝え、接続を閉じ始める印 | [TCPの接続と切断](../intermediate/03-net/03-tcp.md) |
| ☆tcpdump | パケットを記録して表示するコマンド | [TCPの接続と切断](../intermediate/03-net/03-tcp.md) |
| ☆一時的なポート（Ephemeral port） | クライアント側で、OSが空いている番号を選んで使うポート | [TCPの接続と切断](../intermediate/03-net/03-tcp.md) |
| <span class="term-star">★</span>TLS | 通信を暗号化し、相手を証明書で確かめる仕組み。HTTPSはHTTP＋TLS | [HTTPの詳細とTLS](../intermediate/03-net/04-https.md) |
| <span class="term-star">★</span>サーバー証明書（Server certificate） | 「この名前の持ち主は、この鍵を持っている」と認証局が署名したもの | [HTTPの詳細とTLS](../intermediate/03-net/04-https.md) |
| <span class="term-star">★</span>状態コード（Status code） | レスポンスの結果を表す3けたの数 | [HTTPの詳細とTLS](../intermediate/03-net/04-https.md) |
| ☆認証局（CA） | 証明書に署名する、信用された組織 | [HTTPの詳細とTLS](../intermediate/03-net/04-https.md) |
| ☆SAN（Subject Alternative Name） | 証明書が使える名前の一覧 | [HTTPの詳細とTLS](../intermediate/03-net/04-https.md) |
| ☆HSTS | 次からはHTTPSだけで来るように、ブラウザに伝えるヘッダー | [HTTPの詳細とTLS](../intermediate/03-net/04-https.md) |
| <span class="term-star">★</span>切り分け（Troubleshooting） | 原因の場所を、1段ずつ確かめて絞り込むこと | [レビュー：通信の障害を調べる](../intermediate/03-net/05-review.md) |
| <span class="term-star">★</span>シリアル（SOA serial） | ゾーンの版の番号。上がったときだけセカンダリが写し直す | [レビュー：通信の障害を調べる](../intermediate/03-net/05-review.md) |
| ☆プライマリ・セカンダリ | ゾーンを書くネームサーバーと、それを写すネームサーバー | [レビュー：通信の障害を調べる](../intermediate/03-net/05-review.md) |
| ☆ゾーン転送（Zone transfer） | セカンダリが、プライマリからゾーンを写すこと | [レビュー：通信の障害を調べる](../intermediate/03-net/05-review.md) |
| ☆障害の報告（Postmortem） | 原因・影響・直し方・再発を防ぐことをまとめた文書 | [レビュー：通信の障害を調べる](../intermediate/03-net/05-review.md) |

## 04 プログラミング

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>オブジェクト（Object） | 型と中身を持つ、メモリ上の値。Pythonでは、すべての値がオブジェクト | [型と値のしくみ](../intermediate/04-prog/01-types.md) |
| <span class="term-star">★</span>ミュータブル（Mutable） | 作ったあとで中身を変更できること。リスト・辞書・集合 | [型と値のしくみ](../intermediate/04-prog/01-types.md) |
| <span class="term-star">★</span>イミュータブル（Immutable） | 作ったあとで中身を変更できないこと。数・文字列・タプル | [型と値のしくみ](../intermediate/04-prog/01-types.md) |
| <span class="term-star">★</span>浮動小数点数（Floating point） | 数を2進数の「桁と小数点の位置」で表す方式。`float`。0.1などは正確に表せない | [型と値のしくみ](../intermediate/04-prog/01-types.md) |
| <span class="term-star">★</span>Decimal | 10進数のまま計算する、Pythonの数の型。金額の計算に使う | [型と値のしくみ](../intermediate/04-prog/01-types.md) |
| ☆浅いコピー / 深いコピー | 外側だけをコピーするか、中身までコピーするか | [型と値のしくみ](../intermediate/04-prog/01-types.md) |
| ☆参照（Reference） | 変数がオブジェクトを指していること | [型と値のしくみ](../intermediate/04-prog/01-types.md) |
| <span class="term-star">★</span>タプル（Tuple） | 順番がある、変更できない値の組 | [データ構造の使い分け](../intermediate/04-prog/02-structures.md) |
| <span class="term-star">★</span>集合（Set） | 重複がなく、順番のない値の集まり。「含まれているか」をすぐ調べられる | [データ構造の使い分け](../intermediate/04-prog/02-structures.md) |
| <span class="term-star">★</span>ハッシュ値（Hash value） | 値から計算する番号。集合や辞書は、この番号で値をしまう棚を決める | [データ構造の使い分け](../intermediate/04-prog/02-structures.md) |
| <span class="term-star">★</span>break / continue | ループを終わらせる命令／今回の残りを飛ばす命令 | [データ構造の使い分け](../intermediate/04-prog/02-structures.md) |
| ☆ハッシュできる（Hashable） | 中身が変わらず、ハッシュ値を計算できること | [データ構造の使い分け](../intermediate/04-prog/02-structures.md) |
| ☆while | 条件が正しいあいだ、くり返す書き方 | [データ構造の使い分け](../intermediate/04-prog/02-structures.md) |
| <span class="term-star">★</span>型ヒント（Type hint） | 変数・引数・戻り値に入る値の型を書いた説明。実行中には確かめない | [型ヒントとデータクラス](../intermediate/04-prog/03-dataclass.md) |
| <span class="term-star">★</span>データクラス（Data class） | `@dataclass`で、欄と型を書くだけで作れるクラス | [型ヒントとデータクラス](../intermediate/04-prog/03-dataclass.md) |
| <span class="term-star">★</span>型チェッカー（Type checker） | 型ヒントを読み、実行せずに型の誤りを探す道具。mypyなど | [型ヒントとデータクラス](../intermediate/04-prog/03-dataclass.md) |
| ☆`__post_init__` | データクラスを作った直後に呼ばれる関数。値の確かめに使う | [型ヒントとデータクラス](../intermediate/04-prog/03-dataclass.md) |
| ☆frozen | データクラスを、作ったあとで変更できないようにする設定 | [型ヒントとデータクラス](../intermediate/04-prog/03-dataclass.md) |
| <span class="term-star">★</span>モジュール（Module） | 1つの`.py`ファイル。`import`して使う | [パッケージとモジュール](../intermediate/04-prog/04-package.md) |
| <span class="term-star">★</span>パッケージ（Package） | モジュールをまとめた、`__init__.py`のあるフォルダ | [パッケージとモジュール](../intermediate/04-prog/04-package.md) |
| <span class="term-star">★</span>リファクタリング（Refactoring） | 動きを変えずに、プログラムの作りを整えること | [パッケージとモジュール](../intermediate/04-prog/04-package.md) |
| ☆`sys.path` | Pythonがモジュールを探す場所のリスト | [パッケージとモジュール](../intermediate/04-prog/04-package.md) |
| ☆循環import | 2つのモジュールが、お互いを`import`し合うこと。エラーの原因になる | [パッケージとモジュール](../intermediate/04-prog/04-package.md) |
| <span class="term-star">★</span>O記法（Big O notation） | 件数が増えたときの、時間の増え方を表す書き方 | [計算量とソート](../intermediate/04-prog/05-sort.md) |
| <span class="term-star">★</span>ソート（Sort） | データを、決まった順番に並べかえること | [計算量とソート](../intermediate/04-prog/05-sort.md) |
| <span class="term-star">★</span>安定なソート（Stable sort） | 同じ値の要素の、元の順番を保つソート | [計算量とソート](../intermediate/04-prog/05-sort.md) |
| <span class="term-star">★</span>再帰（Recursion） | 関数が、自分自身を呼び出すこと | [計算量とソート](../intermediate/04-prog/05-sort.md) |
| ☆挿入ソート / マージソート | 正しい位置に差し込むソート／分けて合わせるソート | [計算量とソート](../intermediate/04-prog/05-sort.md) |
| <span class="term-star">★</span>依存（Dependency） | 関数やプログラムが、動くために頼っているもの | [テストしやすい設計](../intermediate/04-prog/06-testable.md) |
| <span class="term-star">★</span>依存の注入（Dependency injection） | 依存を中で作らず、引数などで外から渡すこと | [テストしやすい設計](../intermediate/04-prog/06-testable.md) |
| <span class="term-star">★</span>fixture | テストの下準備を返す、pytestの仕組み | [テストしやすい設計](../intermediate/04-prog/06-testable.md) |
| ☆parametrize | 同じテストを、いろいろな入力で何回も実行する、pytestの仕組み | [テストしやすい設計](../intermediate/04-prog/06-testable.md) |
| ☆テストダブル（Test double） | テストのために、本物のかわりに使う値や関数。決まった日時を返す時計など | [テストしやすい設計](../intermediate/04-prog/06-testable.md) |
| <span class="term-star">★</span>要件（Requirement） | 作るものに求められること。依頼の文章には、全部は書いていない | [設計を自分で考える](../intermediate/04-prog/07-design.md) |
| <span class="term-star">★</span>インターフェース（Interface） | 部品の使い方（名前・引数・戻り値）。中の作りとは分けて決める | [設計を自分で考える](../intermediate/04-prog/07-design.md) |
| <span class="term-star">★</span>設計（Design） | 要件を、どんな部品に分けて、どうつなぐかを決めること | [設計を自分で考える](../intermediate/04-prog/07-design.md) |
| ☆設計メモ | 分け方・決めたこと・迷ったことを短く書いた文書 | [設計を自分で考える](../intermediate/04-prog/07-design.md) |

## 05 Git・GitHub

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>revert | 指定したコミットを打ち消す、新しいコミットを作ること | [取り消しと書き直し](../intermediate/05-git/01-undo.md) |
| <span class="term-star">★</span>reset | ブランチが指すコミットを、前に戻すこと。履歴が書きかわる | [取り消しと書き直し](../intermediate/05-git/01-undo.md) |
| <span class="term-star">★</span>HEAD | 今いるところ（今のブランチの最新のコミット）を指す名前 | [取り消しと書き直し](../intermediate/05-git/01-undo.md) |
| ☆restore | 作業中のファイルや、ステージを元に戻すコマンド | [取り消しと書き直し](../intermediate/05-git/01-undo.md) |
| ☆reflog | HEADが動いた記録。resetで戻したコミットを探すのに使う | [取り消しと書き直し](../intermediate/05-git/01-undo.md) |
| <span class="term-star">★</span>rebase | 自分のコミットを、別のコミットの先に付け直すこと | [rebaseと履歴の整理](../intermediate/05-git/02-rebase.md) |
| <span class="term-star">★</span>マージコミット（Merge commit） | 2つの履歴をつなぐために作られるコミット | [rebaseと履歴の整理](../intermediate/05-git/02-rebase.md) |
| <span class="term-star">★</span>コンフリクト（Conflict） | 同じ場所を両方が変えていて、自動でまとめられない状態 | [rebaseと履歴の整理](../intermediate/05-git/02-rebase.md) |
| ☆対話的rebase | `git rebase -i`。コミットをまとめる・消す・直すことができる | [rebaseと履歴の整理](../intermediate/05-git/02-rebase.md) |
| ☆強制push | `git push --force`。リモートの履歴を、自分の履歴で上書きすること | [rebaseと履歴の整理](../intermediate/05-git/02-rebase.md) |
| <span class="term-star">★</span>ブランチ保護（Branch protection） | 特定のブランチへの直接pushや、条件を満たさないマージを禁止するGitHubの機能 | [チームのブランチ運用](../intermediate/05-git/03-team.md) |
| <span class="term-star">★</span>CODEOWNERS | ファイルごとに、レビューする人を決めるファイル | [チームのブランチ運用](../intermediate/05-git/03-team.md) |
| <span class="term-star">★</span>フック（Hook） | Gitが、コミットなどのタイミングで自動的に実行するプログラム | [チームのブランチ運用](../intermediate/05-git/03-team.md) |
| ☆Conventional Commits | `種類: 要約`の形でコミットメッセージを書く決まり | [チームのブランチ運用](../intermediate/05-git/03-team.md) |
| ☆ステータスチェック | PRで自動的に動くテストなどの結果。合格をマージの条件にできる | [チームのブランチ運用](../intermediate/05-git/03-team.md) |
| <span class="term-star">★</span>コードレビュー（Code review） | ほかの人が書いたコードを読み、問題を見つけて伝えること | [PRレビューの実践](../intermediate/05-git/04-pr-review.md) |
| <span class="term-star">★</span>秘密情報（Secret） | APIキー・パスワード・秘密鍵など、他人に知られてはいけない値 | [PRレビューの実践](../intermediate/05-git/04-pr-review.md) |
| <span class="term-star">★</span>環境変数（Environment variable） | プログラムの外から渡す設定の値。秘密情報をコードに書かずに渡すのに使う | [PRレビューの実践](../intermediate/05-git/04-pr-review.md) |
| ☆Approve / Request changes | GitHubのレビューの結果。承認／修正の依頼 | [PRレビューの実践](../intermediate/05-git/04-pr-review.md) |

## 06 Web

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>Cookie | サーバーがブラウザに預け、ブラウザが次のリクエストで送り返す小さなデータ | [Cookieとセッション](../intermediate/06-web/01-session.md) |
| <span class="term-star">★</span>セッション（Session） | サーバーが、ログインなどの状態を、複数のリクエストにまたがって覚えておく仕組み | [Cookieとセッション](../intermediate/06-web/01-session.md) |
| <span class="term-star">★</span>ステートレス（Stateless） | 前のリクエストの状態を覚えていないこと。HTTPの性質 | [Cookieとセッション](../intermediate/06-web/01-session.md) |
| <span class="term-star">★</span>セッションID | セッションを見分けるための、推測できない文字列 | [Cookieとセッション](../intermediate/06-web/01-session.md) |
| ☆HttpOnly / Secure / SameSite | Cookieの属性。JavaScriptから読めない／HTTPSだけ／ほかのサイトから送らない | [Cookieとセッション](../intermediate/06-web/01-session.md) |
| <span class="term-star">★</span>エンドポイント（Endpoint） | APIの、パスとメソッドの組み合わせごとの窓口 | [FastAPIでAPIを作る](../intermediate/06-web/02-fastapi.md) |
| <span class="term-star">★</span>ステータスコード（Status code） | レスポンスの結果を表す3けたの数。2xxは成功、4xxは送る側の問題 | [FastAPIでAPIを作る](../intermediate/06-web/02-fastapi.md) |
| <span class="term-star">★</span>バリデーション（Validation） | 受け取ったデータが、決めた形と条件に合っているか確かめること | [FastAPIでAPIを作る](../intermediate/06-web/02-fastapi.md) |
| ☆Pydantic | Pythonで、データの形を決めて確かめるライブラリ。FastAPIが使う | [FastAPIでAPIを作る](../intermediate/06-web/02-fastapi.md) |
| ☆OpenAPI | APIの仕様を書くための、決まった形式 | [FastAPIでAPIを作る](../intermediate/06-web/02-fastapi.md) |
| <span class="term-star">★</span>fetch | JavaScriptから、HTTPのリクエストを送る関数 | [画面からAPIを呼ぶ](../intermediate/06-web/03-fetch.md) |
| <span class="term-star">★</span>非同期処理（Asynchronous） | 時間のかかる処理の終わりを待つあいだ、ほかの処理を止めない進め方 | [画面からAPIを呼ぶ](../intermediate/06-web/03-fetch.md) |
| <span class="term-star">★</span>async / await | 非同期処理の結果を、順番に書いたように待てる書き方 | [画面からAPIを呼ぶ](../intermediate/06-web/03-fetch.md) |
| ☆Promise | 「あとで結果が届く」ことを表すJavaScriptの値 | [画面からAPIを呼ぶ](../intermediate/06-web/03-fetch.md) |
| ☆JavaScriptのモジュール | `export`と`import`で、ファイルどうしをつなぐ仕組み | [画面からAPIを呼ぶ](../intermediate/06-web/03-fetch.md) |

## 07 データベース

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>集計関数（Aggregate function） | 複数の行から1つの値を作る関数。`COUNT`・`SUM`など | [集計と結合](../intermediate/07-db/01-groupby.md) |
| <span class="term-star">★</span>GROUP BY | 行を、列の値ごとのグループに分ける | [集計と結合](../intermediate/07-db/01-groupby.md) |
| <span class="term-star">★</span>HAVING | グループに分けて集計したあとで、グループを絞り込む | [集計と結合](../intermediate/07-db/01-groupby.md) |
| <span class="term-star">★</span>LEFT JOIN | 左の表の行をすべて残して、右の表をつなぐ。相手がなければ右の列は`NULL` | [集計と結合](../intermediate/07-db/01-groupby.md) |
| ☆NULL | 値がないことを表す特別な値。`= NULL`ではなく`IS NULL`で比べる | [集計と結合](../intermediate/07-db/01-groupby.md) |
| <span class="term-star">★</span>正規化（Normalization） | 1つの事実を1か所に書くように、表を分けること | [表の設計と正規化](../intermediate/07-db/02-normalize.md) |
| <span class="term-star">★</span>主キー（Primary key） | 表の中で、行を1つに決められる列（または列の組） | [表の設計と正規化](../intermediate/07-db/02-normalize.md) |
| <span class="term-star">★</span>外部キー（Foreign key） | ほかの表の主キーを指す列。ない値を入れられなくする | [表の設計と正規化](../intermediate/07-db/02-normalize.md) |
| <span class="term-star">★</span>制約（Constraint） | 表に入れてよい値の決まり。決まりに合わないデータを断る | [表の設計と正規化](../intermediate/07-db/02-normalize.md) |
| ☆ER図 | 表（Entity）と、表どうしの関係（Relationship）を描いた図 | [表の設計と正規化](../intermediate/07-db/02-normalize.md) |
| ☆UPSERT | なければ追加し、あれば更新する（または何もしない）書き方 | [表の設計と正規化](../intermediate/07-db/02-normalize.md) |
| <span class="term-star">★</span>トランザクション（Transaction） | 複数の操作を、全部成功か全部取り消しかの1つのまとまりにする仕組み | [トランザクションと同時実行](../intermediate/07-db/03-transaction.md) |
| <span class="term-star">★</span>コミット / ロールバック | トランザクションの変更を確定する / 取り消す | [トランザクションと同時実行](../intermediate/07-db/03-transaction.md) |
| <span class="term-star">★</span>更新の消失（Lost update） | 同時に書きかえたとき、片方の変更が上書きされて消えること | [トランザクションと同時実行](../intermediate/07-db/03-transaction.md) |
| <span class="term-star">★</span>分離レベル（Isolation level） | 同時に動くトランザクションが、お互いの変更をどこまで見るかの決まり | [トランザクションと同時実行](../intermediate/07-db/03-transaction.md) |
| ☆ACID | トランザクションが守る4つの性質（原子性・一貫性・独立性・永続性）の頭文字 | [トランザクションと同時実行](../intermediate/07-db/03-transaction.md) |
| ☆競合状態（Race condition） | 処理の順番やタイミングによって、結果が変わってしまう状態 | [トランザクションと同時実行](../intermediate/07-db/03-transaction.md) |
| <span class="term-star">★</span>ORM（Object-Relational Mapping） | 表の行とプログラムのオブジェクトを対応させ、SQLを書かずにデータを扱う仕組み | [ORMとマイグレーション](../intermediate/07-db/04-orm.md) |
| <span class="term-star">★</span>マイグレーション（Migration） | データベースの表の変更を、番号付きのファイルとして記録し、順番に当てる仕組み | [ORMとマイグレーション](../intermediate/07-db/04-orm.md) |
| <span class="term-star">★</span>N+1問題 | 一覧を1回読んだあと、1件ごとに追加のSQLが走り、SQLの回数が件数に比例して増える問題 | [ORMとマイグレーション](../intermediate/07-db/04-orm.md) |
| ☆遅延読み込み（Lazy loading） | つながった先のデータを、使うときに初めて読み込むこと | [ORMとマイグレーション](../intermediate/07-db/04-orm.md) |
| <span class="term-star">★</span>バックアップ（Backup） | 事故に備えて、データの複製を別に取っておくこと | [バックアップと復元](../intermediate/07-db/05-backup.md) |
| <span class="term-star">★</span>復元（Restore） | バックアップから、データを元の状態に戻すこと | [バックアップと復元](../intermediate/07-db/05-backup.md) |
| <span class="term-star">★</span>RPO / RTO | どの時点まで戻れればよいか / どれくらいの時間で戻せればよいか | [バックアップと復元](../intermediate/07-db/05-backup.md) |
| ☆WAL（Write-Ahead Logging） | 変更を先に別のファイル（ログ）に書いてから、本体に移す仕組み | [バックアップと復元](../intermediate/07-db/05-backup.md) |
| ☆3-2-1の決まり | 3つのコピーを、2種類の記録場所に、1つは別の場所に置く、という目安 | [バックアップと復元](../intermediate/07-db/05-backup.md) |

## 08 コンテナ

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>ボリューム（Volume） | Dockerが管理する、コンテナの外の保存場所。コンテナを消してもデータが残る | [ボリュームとネットワーク](../intermediate/08-virt/01-volume-network.md) |
| <span class="term-star">★</span>Dockerネットワーク | コンテナどうしをつなぐ仮想のネットワーク。自分で作ると、名前で通信できる | [ボリュームとネットワーク](../intermediate/08-virt/01-volume-network.md) |
| <span class="term-star">★</span>ポートの公開（-p） | パソコンのポートに来た通信を、コンテナのポートに転送すること | [ボリュームとネットワーク](../intermediate/08-virt/01-volume-network.md) |
| ☆冪等（べきとう） | 何回実行しても、同じ結果になること | [ボリュームとネットワーク](../intermediate/08-virt/01-volume-network.md) |
| ☆名前のないボリューム | 名前を付けずに作られたボリューム。長い番号だけが付く | [ボリュームとネットワーク](../intermediate/08-virt/01-volume-network.md) |
| <span class="term-star">★</span>ヘルスチェック（Health check） | サービスが正しく動いていて、使える状態かを定期的に確かめる仕組み | [Docker Composeで組み立てる](../intermediate/08-virt/02-compose.md) |
| ☆Redis | メモリにデータを置く、とても速いデータベース。キャッシュによく使われる | [Docker Composeで組み立てる](../intermediate/08-virt/02-compose.md) |
| ☆.env | 環境ごとに違う値や、秘密の値を書いておくファイル。Gitに入れない | [Docker Composeで組み立てる](../intermediate/08-virt/02-compose.md) |
| <span class="term-star">★</span>マルチステージビルド（Multi-stage build） | Dockerfileを複数の段に分け、最後の段に必要なものだけを持ってくる書き方 | [小さく安全なイメージ](../intermediate/08-virt/03-small-image.md) |
| <span class="term-star">★</span>.dockerignore | イメージを作るときに、送らない（入れない）ファイルを書くファイル | [小さく安全なイメージ](../intermediate/08-virt/03-small-image.md) |
| <span class="term-star">★</span>レイヤー（Layer） | Dockerfileの命令ごとに積み重なる、イメージの層。変わっていない層は使い回される | [小さく安全なイメージ](../intermediate/08-virt/03-small-image.md) |
| ☆SIGTERM / SIGKILL | プロセスに「止まって」と頼む合図 / 強制的に止める合図 | [小さく安全なイメージ](../intermediate/08-virt/03-small-image.md) |
| ☆PID 1 | コンテナの中で、最初に起動したプロセス。合図を受け取る役目がある | [小さく安全なイメージ](../intermediate/08-virt/03-small-image.md) |
| <span class="term-star">★</span>Pod | Kubernetesで動かす、いちばん小さな単位。1つ以上のコンテナが入る | [Kubernetesの基本](../intermediate/08-virt/04-k8s.md) |
| <span class="term-star">★</span>Deployment | 「同じPodをいくつ動かすか」を書き、数を保ち、版を入れ替える仕組み | [Kubernetesの基本](../intermediate/08-virt/04-k8s.md) |
| <span class="term-star">★</span>Service | いくつものPodの前に置く、変わらない入り口（名前と住所） | [Kubernetesの基本](../intermediate/08-virt/04-k8s.md) |
| ☆マニフェスト（Manifest） | 望む姿を書いたYAMLのファイル | [Kubernetesの基本](../intermediate/08-virt/04-k8s.md) |
| ☆ローリングアップデート（Rolling update） | 古いPodを少しずつ新しいPodに入れ替えて、止めずに版を上げるやり方 | [Kubernetesの基本](../intermediate/08-virt/04-k8s.md) |

## 09 クラウド

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>VPC（Virtual Private Cloud） | クラウドの中に作る、自分専用のネットワーク | [VPCの設計](../intermediate/09-cloud/01-vpc.md) |
| <span class="term-star">★</span>サブネット（Subnet） | VPCを、さらに小さく分けたネットワーク。層やゾーンごとに作る | [VPCの設計](../intermediate/09-cloud/01-vpc.md) |
| <span class="term-star">★</span>ルートテーブル（Route table） | 宛先ごとに、通信をどこへ送るかを決めた表 | [VPCの設計](../intermediate/09-cloud/01-vpc.md) |
| <span class="term-star">★</span>NATゲートウェイ | 中からインターネットへ出る通信だけを通し、外から中へは入れない出口 | [VPCの設計](../intermediate/09-cloud/01-vpc.md) |
| ☆アベイラビリティゾーン（AZ） | 同じ地域の中の、離れた場所にあるデータセンターのまとまり | [VPCの設計](../intermediate/09-cloud/01-vpc.md) |
| ☆インターネットゲートウェイ | VPCとインターネットをつなぐ出入口 | [VPCの設計](../intermediate/09-cloud/01-vpc.md) |
| <span class="term-star">★</span>IAM（Identity and Access Management） | だれが、どのリソースに、何をしてよいかを管理する仕組み | [IAMと最小権限](../intermediate/09-cloud/02-iam.md) |
| <span class="term-star">★</span>ポリシー（Policy） | 許す操作・拒否する操作を書いたJSONの文書 | [IAMと最小権限](../intermediate/09-cloud/02-iam.md) |
| <span class="term-star">★</span>明示的な拒否 / 暗黙の拒否 | `Deny`と書いたことによる拒否 / 何も許していないことによる拒否 | [IAMと最小権限](../intermediate/09-cloud/02-iam.md) |
| ☆ARN（Amazon Resource Name） | AWSのリソースを1つに決める名前 | [IAMと最小権限](../intermediate/09-cloud/02-iam.md) |
| ☆IAMロール | サーバーやプログラムに、一時的な権限を渡すための仕組み | [IAMと最小権限](../intermediate/09-cloud/02-iam.md) |
| <span class="term-star">★</span>セキュリティグループ（Security group） | リソースに付ける、通してよい通信のリスト。allowだけを書く | [クラウドでWebアプリを組み立てる](../intermediate/09-cloud/03-webapp.md) |
| ☆ステートフル（Stateful） | 通した通信の返事は、自動で通すこと | [クラウドでWebアプリを組み立てる](../intermediate/09-cloud/03-webapp.md) |
| ☆多層防御（Defense in depth） | 1つの守りが破れても大丈夫なように、守りを重ねること | [クラウドでWebアプリを組み立てる](../intermediate/09-cloud/03-webapp.md) |

## 10 DevOps

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>パイプライン（Pipeline） | テスト・ビルド・デプロイなどの手順を、順番につないで自動で動かす仕組み | [テストからデプロイまでのパイプライン](../intermediate/10-devops/01-pipeline.md) |
| <span class="term-star">★</span>コンテナレジストリ（Container registry） | コンテナのイメージを置いておき、取り出せる場所 | [テストからデプロイまでのパイプライン](../intermediate/10-devops/01-pipeline.md) |
| <span class="term-star">★</span>GITHUB_TOKEN | ワークフローに自動で渡される、そのリポジトリを操作するための一時的な鍵 | [テストからデプロイまでのパイプライン](../intermediate/10-devops/01-pipeline.md) |
| ☆ジョブ / ステップ | ワークフローの中の、別々の機械で動く単位 / ジョブの中の1つ1つの手順 | [テストからデプロイまでのパイプライン](../intermediate/10-devops/01-pipeline.md) |
| ☆タグ（イメージの） | イメージに付ける名札。版やコミットの番号を付ける | [テストからデプロイまでのパイプライン](../intermediate/10-devops/01-pipeline.md) |
| <span class="term-star">★</span>Secrets | パスワードやAPIキーなど、知られてはいけない設定の値。GitHubではリポジトリや環境ごとに登録できる | [Secretsと環境の分け方](../intermediate/10-devops/02-secrets.md) |
| <span class="term-star">★</span>ローテーション（Rotation） | 鍵やパスワードを、新しいものに変えること | [Secretsと環境の分け方](../intermediate/10-devops/02-secrets.md) |
| ☆ステージング（Staging） | 本番に近い形で、本番に出す前に確かめる環境 | [Secretsと環境の分け方](../intermediate/10-devops/02-secrets.md) |
| ☆フェイルファスト（Fail fast） | 問題があれば、早い段階ですぐに止まること | [Secretsと環境の分け方](../intermediate/10-devops/02-secrets.md) |
| <span class="term-star">★</span>state（状態ファイル） | Terraformが、作ったリソースと、その属性を覚えておくファイル | [Terraformの状態ファイル](../intermediate/10-devops/03-terraform-state.md) |
| <span class="term-star">★</span>plan | 設定とstate・本物を見比べて、何をするかを示したもの | [Terraformの状態ファイル](../intermediate/10-devops/03-terraform-state.md) |
| <span class="term-star">★</span>ロック（State locking） | stateを書くあいだ、ほかの人が書けないようにすること | [Terraformの状態ファイル](../intermediate/10-devops/03-terraform-state.md) |
| ☆リモートバックエンド | stateを、手元ではなく共有の場所（S3など）に置く仕組み | [Terraformの状態ファイル](../intermediate/10-devops/03-terraform-state.md) |
| ☆ドリフト（Drift） | Terraformの外で、本物のリソースが変わってしまうこと | [Terraformの状態ファイル](../intermediate/10-devops/03-terraform-state.md) |
| ☆moved ブロック | リソースの名前が変わったことを、Terraformに伝える書き方 | [Terraformの状態ファイル](../intermediate/10-devops/03-terraform-state.md) |
| <span class="term-star">★</span>終了コード（Exit code） | コマンドが終わったときに返す数。0が成功、それ以外が失敗 | [レビュー：壊れたパイプライン](../intermediate/10-devops/04-review.md) |
| <span class="term-star">★</span>偽りの合格（False green） | 本当は問題があるのに、CIが合格になってしまうこと | [レビュー：壊れたパイプライン](../intermediate/10-devops/04-review.md) |
| ☆actionlint | GitHub Actionsのワークフローを検査するツール | [レビュー：壊れたパイプライン](../intermediate/10-devops/04-review.md) |
| ☆github.ref | ワークフローを動かしたブランチやタグの、完全な名前（`refs/heads/main`など） | [レビュー：壊れたパイプライン](../intermediate/10-devops/04-review.md) |

## 11 セキュリティ

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>OWASP Top 10 | Webアプリの、特に重要なセキュリティのリスクを10個にまとめたもの | [OWASP Top 10とXSS](../intermediate/11-sec/01-xss.md) |
| <span class="term-star">★</span>XSS（Cross-Site Scripting） | 外から来た文字が、ページの中でスクリプトとして動いてしまう脆弱性 | [OWASP Top 10とXSS](../intermediate/11-sec/01-xss.md) |
| <span class="term-star">★</span>エスケープ（Escape） | 特別な意味を持つ文字を、ただの文字として扱われる形に置きかえること | [OWASP Top 10とXSS](../intermediate/11-sec/01-xss.md) |
| <span class="term-star">★</span>CSP（Content Security Policy） | ページで動かしてよいスクリプトなどを、ブラウザに伝える仕組み | [OWASP Top 10とXSS](../intermediate/11-sec/01-xss.md) |
| ☆インジェクション（Injection） | 外から来た文字が、命令（HTML・SQL・コマンド）の一部として解釈されてしまうこと | [OWASP Top 10とXSS](../intermediate/11-sec/01-xss.md) |
| ☆スキーム（Scheme） | URLの最初の、`https:`や`javascript:`の部分 | [OWASP Top 10とXSS](../intermediate/11-sec/01-xss.md) |
| <span class="term-star">★</span>秘密鍵 / 公開鍵 | 自分だけが持つ鍵 / 配ってよい鍵。秘密鍵で署名し、公開鍵で検証する | [公開鍵暗号とSSH](../intermediate/11-sec/02-ssh.md) |
| <span class="term-star">★</span>署名と検証 | 秘密鍵で「本人が作り、書きかえられていない」印を付けること / それを公開鍵で確かめること | [公開鍵暗号とSSH](../intermediate/11-sec/02-ssh.md) |
| <span class="term-star">★</span>指紋（Fingerprint） | 公開鍵をハッシュにした、短い見分け用の文字 | [公開鍵暗号とSSH](../intermediate/11-sec/02-ssh.md) |
| <span class="term-star">★</span>中間者攻撃（Man-in-the-middle attack） | 通信の間に入って、相手になりすましたり、盗み見たりする攻撃 | [公開鍵暗号とSSH](../intermediate/11-sec/02-ssh.md) |
| ☆known_hosts | つないだことのあるサーバーの公開鍵を覚えておくファイル | [公開鍵暗号とSSH](../intermediate/11-sec/02-ssh.md) |
| ☆authorized_keys | ログインを許す人の公開鍵を並べたファイル | [公開鍵暗号とSSH](../intermediate/11-sec/02-ssh.md) |
| <span class="term-star">★</span>認証（Authentication） | 相手がだれかを確かめること | [認証と認可](../intermediate/11-sec/03-auth.md) |
| <span class="term-star">★</span>認可（Authorization） | 確かめた相手が、何をしてよいかを決めること | [認証と認可](../intermediate/11-sec/03-auth.md) |
| <span class="term-star">★</span>塩（ソルト、Salt） | パスワードごとに足す、ランダムな値。同じパスワードでも、違うハッシュになる | [認証と認可](../intermediate/11-sec/03-auth.md) |
| <span class="term-star">★</span>トークン（Token） | ログインのあとに渡す、本人であることを示す文字列 | [認証と認可](../intermediate/11-sec/03-auth.md) |
| ☆HMAC | 鍵を使って作る、書きかえを見抜くための署名 | [認証と認可](../intermediate/11-sec/03-auth.md) |
| ☆JWT（JSON Web Token） | 署名つきのトークンの、広く使われている形 | [認証と認可](../intermediate/11-sec/03-auth.md) |
| <span class="term-star">★</span>ライセンス（License） | ソフトウェアなどを使うときの条件 | [利用規約とライセンスの組み合わせ](../intermediate/11-sec/04-license.md) |
| <span class="term-star">★</span>SPDX | ライセンスの名前と組み合わせを、決まった書き方で表す仕組み | [利用規約とライセンスの組み合わせ](../intermediate/11-sec/04-license.md) |
| <span class="term-star">★</span>利用規約（Terms of Service） | サービスを使うときの決まり | [利用規約とライセンスの組み合わせ](../intermediate/11-sec/04-license.md) |
| ☆パーミッシブ（Permissive）ライセンス | MIT・BSDなど、条件が少なく、自由に使えるライセンス | [利用規約とライセンスの組み合わせ](../intermediate/11-sec/04-license.md) |
| ☆コピーレフト（Copyleft） | 書きかえたものや組み合わせたものにも、同じ条件を求める考え方（GPL・AGPLなど） | [利用規約とライセンスの組み合わせ](../intermediate/11-sec/04-license.md) |
| ☆デュアルライセンス（Dual license） | 2つのライセンスから選べるようにしたもの（例：AGPLか、有料の商用ライセンス） | [利用規約とライセンスの組み合わせ](../intermediate/11-sec/04-license.md) |

## 12 運用

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>構造化ログ（Structured logging） | 決まった欄を持つ形（JSONなど）で書くログ | [構造化ログと検索](../intermediate/12-ops/01-logs.md) |
| <span class="term-star">★</span>ログレベル（Log level） | ログの重さ。DEBUG・INFO・WARNING・ERROR・CRITICAL | [構造化ログと検索](../intermediate/12-ops/01-logs.md) |
| <span class="term-star">★</span>リクエストID（Request ID） | 1つのリクエストの処理で書くログに、共通で付ける印 | [構造化ログと検索](../intermediate/12-ops/01-logs.md) |
| ☆ログの集約（Log aggregation） | 複数のサーバーのログを、1か所に集めて検索できるようにすること | [構造化ログと検索](../intermediate/12-ops/01-logs.md) |
| ☆トレースバック（Traceback） | 例外が起きたときの、呼び出しの道すじ | [構造化ログと検索](../intermediate/12-ops/01-logs.md) |
| <span class="term-star">★</span>メトリクス（Metrics） | 一定の時間ごとにまとめた数字（数・割合・時間など） | [メトリクスとアラート](../intermediate/12-ops/02-metrics.md) |
| <span class="term-star">★</span>パーセンタイル（Percentile） | 小さい順に並べたとき、全体の何％がその値以下かを表す値。p95なら95％ | [メトリクスとアラート](../intermediate/12-ops/02-metrics.md) |
| <span class="term-star">★</span>アラート（Alert） | 決まりを満たしたときに、人に知らせること | [メトリクスとアラート](../intermediate/12-ops/02-metrics.md) |
| ☆4つのゴールデンシグナル | レイテンシー・トラフィック・エラー・サチュレーション | [メトリクスとアラート](../intermediate/12-ops/02-metrics.md) |
| ☆ランブック（Runbook） | アラートが鳴ったときに、何を見て何をするかを書いた手順書 | [メトリクスとアラート](../intermediate/12-ops/02-metrics.md) |
| ☆アラート疲れ（Alert fatigue） | 知らせが多すぎて、大事な知らせまで無視されるようになること | [メトリクスとアラート](../intermediate/12-ops/02-metrics.md) |
| <span class="term-star">★</span>ポストモーテム（Postmortem） | 障害のあとに書く振り返りの文書 | [ポストモーテムを書く](../intermediate/12-ops/03-postmortem.md) |
| <span class="term-star">★</span>ブレームレス（Blameless） | 人を責めずに、仕組みの原因に注目すること | [ポストモーテムを書く](../intermediate/12-ops/03-postmortem.md) |
| <span class="term-star">★</span>再発防止策（Action item） | 同じ障害を起こさない・早く気づく・早く直すための対策 | [ポストモーテムを書く](../intermediate/12-ops/03-postmortem.md) |
| ☆タイムライン（Timeline） | 障害のできごとを、時刻の順に並べたもの | [ポストモーテムを書く](../intermediate/12-ops/03-postmortem.md) |
| ☆検知までの時間（Time to detect） | 障害が始まってから、気づくまでの時間 | [ポストモーテムを書く](../intermediate/12-ops/03-postmortem.md) |

## 13 データ

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>データクレンジング（Data cleansing） | データの形・書き方・誤りを直して、使える形にそろえること | [pandasで整える](../intermediate/13-data/01-pandas.md) |
| <span class="term-star">★</span>結合（merge・join） | 2つの表を、共通の列で横につなぐこと | [pandasで整える](../intermediate/13-data/01-pandas.md) |
| ☆重複の削除（drop_duplicates） | 同じとみなす行を、1つだけ残して消すこと | [pandasで整える](../intermediate/13-data/01-pandas.md) |
| ☆ピボットテーブル（pivot table） | 行と列に項目を並べ、値を集計した表 | [pandasで整える](../intermediate/13-data/01-pandas.md) |
| <span class="term-star">★</span>ウィンドウ関数（Window function） | 行をまとめずに、まわりの行を見た計算（平均・前の行の値など）を足す | [SQLで集計してグラフにする](../intermediate/13-data/02-sql-chart.md) |
| <span class="term-star">★</span>移動平均（Moving average） | 直前の決まった期間の平均を、1日ずつずらしながら出したもの | [SQLで集計してグラフにする](../intermediate/13-data/02-sql-chart.md) |
| ☆前週比（Week over week） | 今週の値が、先週の何%か | [SQLで集計してグラフにする](../intermediate/13-data/02-sql-chart.md) |
| ☆日付の表（Calendar table） | 抜けのない日付の一覧。集計の土台にする | [SQLで集計してグラフにする](../intermediate/13-data/02-sql-chart.md) |
| <span class="term-star">★</span>冪等（Idempotent） | 何回やっても、1回やったときと同じ結果になること | [パイプラインを自動で動かす](../intermediate/13-data/03-pipeline.md) |
| <span class="term-star">★</span>アトミック（Atomic） | 途中の状態が見えず、全部できたか、何もしなかったかのどちらかになること | [パイプラインを自動で動かす](../intermediate/13-data/03-pipeline.md) |
| ☆指数バックオフ（Exponential backoff） | やり直すたびに、待つ時間を2倍などに延ばすこと | [パイプラインを自動で動かす](../intermediate/13-data/03-pipeline.md) |
| ☆バックフィル（Backfill） | できていない過去の分を、あとからまとめて処理すること | [パイプラインを自動で動かす](../intermediate/13-data/03-pipeline.md) |

## 14 AI・機械学習

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>k近傍法（k-nearest neighbors） | 近いk個のデータの値（平均や多数決）で予測する方法 | [前処理と標準化・k近傍法](../intermediate/14-aiml/01-knn.md) |
| <span class="term-star">★</span>標準化（Standardization） | 列ごとに平均0・標準偏差1にそろえること | [前処理と標準化・k近傍法](../intermediate/14-aiml/01-knn.md) |
| <span class="term-star">★</span>データの漏れ（Data leakage） | 予測するときには使えない情報が、学習に入ってしまうこと | [前処理と標準化・k近傍法](../intermediate/14-aiml/01-knn.md) |
| ☆特徴（Feature） | 予測の手がかりにする値（曜日・気温など） | [前処理と標準化・k近傍法](../intermediate/14-aiml/01-knn.md) |
| ☆平均絶対誤差（MAE） | 予測と実際の差の大きさの平均 | [前処理と標準化・k近傍法](../intermediate/14-aiml/01-knn.md) |
| <span class="term-star">★</span>交差検証（Cross-validation） | データを何通りにも分け、学習と確かめを繰り返して、平均で評価すること | [モデルの比べ方](../intermediate/14-aiml/02-model-select.md) |
| <span class="term-star">★</span>ハイパーパラメータ（Hyperparameter） | 人が決めるモデルの設定（k近傍法のkなど） | [モデルの比べ方](../intermediate/14-aiml/02-model-select.md) |
| ☆確かめ用のデータ（Validation data） | モデルやハイパーパラメータを選ぶために使うデータ | [モデルの比べ方](../intermediate/14-aiml/02-model-select.md) |
| ☆過学習（Overfitting） | 学習に使ったデータに合わせすぎて、新しいデータで外れること | [モデルの比べ方](../intermediate/14-aiml/02-model-select.md) |
| <span class="term-star">★</span>構造化出力（Structured outputs） | 答えを、決めたJSONの形で返してもらうしくみ | [Claude APIを呼ぶ](../intermediate/14-aiml/03-claude-api.md) |
| ☆stop_reason | 返事が止まった理由。`end_turn`なら最後まで答えた | [Claude APIを呼ぶ](../intermediate/14-aiml/03-claude-api.md) |
| ☆プロンプトインジェクション（Prompt injection） | 読ませた文の中の指示で、LLMの動きを変えようとすること | [Claude APIを呼ぶ](../intermediate/14-aiml/03-claude-api.md) |
| <span class="term-star">★</span>RAG（Retrieval-Augmented Generation） | 関係のある資料を検索してから、それをもとにLLMに答えてもらう方法 | [検索してから答えるRAG](../intermediate/14-aiml/04-rag.md) |
| <span class="term-star">★</span>Embedding（埋め込み） | 文を、意味の近さが分かる数のベクトルにすること | [検索してから答えるRAG](../intermediate/14-aiml/04-rag.md) |
| ☆コサイン類似度（Cosine similarity） | 2つのベクトルの向きの近さ。1に近いほど似ている | [検索してから答えるRAG](../intermediate/14-aiml/04-rag.md) |
| ☆TF-IDF | 文書の中でよく出て、ほかの文書にはあまり出ない言葉ほど、重くする方法 | [検索してから答えるRAG](../intermediate/14-aiml/04-rag.md) |

## 15 AI開発ツール

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>テスト駆動開発（TDD） | テストを先に書き、それが通るように実装し、整える、を繰り返す進め方 | [テストを先に書いて頼む](../intermediate/15-aidev/01-test-first.md) |
| <span class="term-star">★</span>境界値（Boundary value） | ルールが切りかわる、ちょうどの値。バグが集まりやすい | [テストを先に書いて頼む](../intermediate/15-aidev/01-test-first.md) |
| ☆ミューテーションテスト（Mutation testing） | わざと間違えたコードで、テストが失敗するかを確かめる方法 | [テストを先に書いて頼む](../intermediate/15-aidev/01-test-first.md) |
| <span class="term-star">★</span>Rules（`.claude/rules/`） | 分野やファイルごとのルール。`paths`で、効く範囲を決められる | [ルールとチームの設定](../intermediate/15-aidev/02-team-settings.md) |
| <span class="term-star">★</span>権限のルール（Permission rules） | 道具の使用を、allow（許可）・ask（確認）・deny（禁止）で決める設定 | [ルールとチームの設定](../intermediate/15-aidev/02-team-settings.md) |
| ☆globパターン（Glob pattern） | `**`や`*`で、ファイルの場所をまとめて表す書き方 | [ルールとチームの設定](../intermediate/15-aidev/02-team-settings.md) |
| <span class="term-star">★</span>Hooks | 決まったタイミングで、Claude Codeが必ずコマンドを実行する仕組み | [HooksとSubagentsとMCP](../intermediate/15-aidev/03-hooks.md) |
| <span class="term-star">★</span>MCP（Model Context Protocol） | AIのアプリと、外の道具やデータをつなぐ共通の決まり | [HooksとSubagentsとMCP](../intermediate/15-aidev/03-hooks.md) |
| ☆Subagents | 別の会話で特定の作業をする助手。結果だけを返す | [HooksとSubagentsとMCP](../intermediate/15-aidev/03-hooks.md) |

## 16 システム設計

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>キャッシュアサイド（Cache-aside） | 必要になったときに、アプリがデータベースから読んでキャッシュに置くやり方 | [キャッシュで速くする](../intermediate/16-arch/01-cache.md) |
| <span class="term-star">★</span>無効化（Invalidation） | 元のデータが変わったときに、キャッシュを消すこと | [キャッシュで速くする](../intermediate/16-arch/01-cache.md) |
| <span class="term-star">★</span>ワーカー（Worker） | キューから仕事を取り出して、処理するプログラム | [メッセージキューで分ける](../intermediate/16-arch/02-queue.md) |
| <span class="term-star">★</span>DLQ（Dead-letter queue） | 何度も失敗したメッセージを移しておく、別のキュー | [メッセージキューで分ける](../intermediate/16-arch/02-queue.md) |
| ☆見えなくなる時間（Visibility timeout） | 取り出したメッセージが、ほかのワーカーから見えなくなる時間 | [メッセージキューで分ける](../intermediate/16-arch/02-queue.md) |
| ☆非同期処理（Asynchronous processing） | 頼んだ処理の終わりを待たずに、先に進むやり方 | [メッセージキューで分ける](../intermediate/16-arch/02-queue.md) |
| <span class="term-star">★</span>冪等性（Idempotency） | 同じ操作を何回行っても、1回行ったときと同じ結果になる性質 | [分散システムの難しさ](../intermediate/16-arch/03-distributed.md) |
| <span class="term-star">★</span>冪等性キー（Idempotency key） | 同じリクエストかどうかを見分けるために、呼ぶ側が付ける一意の値 | [分散システムの難しさ](../intermediate/16-arch/03-distributed.md) |
| <span class="term-star">★</span>楽観的ロック（Optimistic locking） | 版番号を比べて、読んだ後にほかの書きかえがあったら、書きかえを断るやり方 | [分散システムの難しさ](../intermediate/16-arch/03-distributed.md) |
| ☆時計のずれ（Clock skew） | コンピュータごとに、時計の時刻が少しずつちがうこと | [分散システムの難しさ](../intermediate/16-arch/03-distributed.md) |

## 17 総合プロジェクト

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>要件定義（Requirements definition） | 何を作るか・作らないか・守る決まりを決めること | [要件定義と設計](../intermediate/17-cap/01-design.md) |
| <span class="term-star">★</span>受け入れ条件（Acceptance criteria） | 「できた」と言える条件。前提・操作・結果で書く | [要件定義と設計](../intermediate/17-cap/01-design.md) |
| ☆スコープ（Scope） | 今回作る範囲 | [要件定義と設計](../intermediate/17-cap/01-design.md) |
| <span class="term-star">★</span>ソルト（Salt） | ハッシュの前に足す、人ごとにちがう乱数 | [ログイン付きのAPI](../intermediate/17-cap/02-api.md) |
| ☆Bearerトークン（Bearer token） | 持っている人を、その本人として扱うトークン | [ログイン付きのAPI](../intermediate/17-cap/02-api.md) |
| <span class="term-star">★</span>自動テスト（Automated test） | コンピュータが実行して、結果が正しいかを確かめるプログラム | [画面とテスト](../intermediate/17-cap/03-web-test.md) |
| ☆E2Eテスト（End-to-end test） | 画面の操作から、データベースまでを通して確かめるテスト | [画面とテスト](../intermediate/17-cap/03-web-test.md) |
| <span class="term-star">★</span>名前付きボリューム（Named volume） | Dockerが管理する、コンテナとは別のデータの置き場所 | [コンテナとCIで届ける](../intermediate/17-cap/04-deliver.md) |
| ☆ビルドキャッシュ（Build cache） | 前に作った層を使い回して、ビルドを速くする仕組み | [コンテナとCIで届ける](../intermediate/17-cap/04-deliver.md) |
| <span class="term-star">★</span>予算の知らせ（Budget alert） | 費用が決めた額の何％を超えたら知らせる仕組み。使うのを止めるとは限らない | [クラウドに公開する準備](../intermediate/17-cap/05-cloud.md) |
| ☆管理されたデータベース（Managed database） | 動かす・バックアップ・更新をクラウドが行うデータベース | [クラウドに公開する準備](../intermediate/17-cap/05-cloud.md) |
| ☆無料枠（Free tier） | 決まった量まで、費用がかからない仕組み | [クラウドに公開する準備](../intermediate/17-cap/05-cloud.md) |
