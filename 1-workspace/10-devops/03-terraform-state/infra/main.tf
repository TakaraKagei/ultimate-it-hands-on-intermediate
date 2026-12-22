# こもれび珈琲の、Terraformの練習（手元にファイルを作るだけ。クラウドには何も作らない）

terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

variable "shop" {
  type    = string
  default = "honten"
}

resource "local_file" "menu" {
  filename = "${path.module}/out/${var.shop}-menu.txt"
  content  = "ブレンド 450\nカフェラテ 520\n"
}

output "menu_path" {
  value = local_file.menu.filename
}
