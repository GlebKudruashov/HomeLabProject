# 🏠 HomeLab Infrastructure

Персональная гибридная серверная инфраструктура (**HomeLab**) на базе **Debian Linux** и пограничного **Border VPS (Ubuntu 24.04)**, построенная по принципу *Infrastructure as Code* с использованием **Docker Compose**. Проект создан для отработки навыков системного администрирования, построения отказоустойчивых гибридных сетей (обход CGNAT), мониторинга, CI/CD-автоматизации и обеспечения информационной безопасности.

---

## 🗺️ Архитектура сети и маршрутизация трафика

```mermaid
flowchart TD
    subgraph Clients ["📱 Клиентские устройства (LAN / Внешние сети)"]
        Laptop["Ноутбук Fedora (Throne / Split Tunneling)"]
        Phone["Смартфон Android (sing-box)"]
    end

    subgraph BorderVPS ["🛡️ Пограничный шлюз — Border VPS (Ubuntu 24.04)"]
        BorderSB["🌐 sing-box Gateway (:8443 Trojan+TLS / :51820 WG)<br/>UFW + Fail2Ban + SSH Hardening"]
    end

    Router["📡 Роутер (192.168.31.1)<br/>NAT / CGNAT провайдера"]

    subgraph HomeServer ["🖥️ HomeLab Server — Debian (192.168.31.79)"]
        HomeSB["🚇 sing-box Bridge<br/>WireGuard-мост (10.10.0.2) + SOCKS5 (:1080)"]
        PiHole["🛡️ Pi-hole (DNS :53)<br/>Фильтрация рекламы + Local DNS (*.homelab)"]
        NPM["🔀 Nginx Proxy Manager (:80 / :443)<br/>Reverse Proxy + Local SSL/TLS (mkcert CA)"]

        subgraph CoreServices ["⚙️ Инфраструктура и DevOps"]
            Vault["🔐 Vaultwarden<br/>Менеджер паролей"]
            Homarr["📊 Homarr<br/>Единый дашборд"]
            Forgejo["🦊 Forgejo + Renovate<br/>Self-hosted Git и автообновления"]
        end

        subgraph Monitoring ["📈 Мониторинг, алертинг и логи"]
            Prom["🔥 Prometheus<br/>Сбор метрик"]
            NodeExp["📡 Node Exporter<br/>Метрики хоста"]
            Grafana["📉 Grafana<br/>Дашборды и графики"]
            Kuma["💓 Uptime Kuma<br/>Мониторинг доступности"]
            TgBot["🤖 Telegram Monitor Bot<br/>Статусы Kuma, ресурсы и Docker"]
            Dozzle["📜 Dozzle<br/>Real-time логи Docker"]
        end

        subgraph StorageMedia ["💾 Хранение данных и медиа"]
            Samba["📁 Samba<br/>Сетевая шара (SMB)"]
            Syncthing["🔄 Syncthing<br/>P2P синхронизация (Obsidian)"]
            Copyparty["🗂️ Copyparty<br/>Веб-файловый менеджер"]
            Media["🎵 Navidrome + Beets<br/>Медиасервер и теггер"]
        end
    end

    Laptop & Phone -->|"1. Trojan + TLS (:8443)"| BorderSB
    BorderSB <-->|"2. WireGuard-мост (10.10.0.0/24)"| HomeSB
    HomeSB -->|"3. Запросы в LAN (192.168.31.0/24)"| NPM
    HomeSB -->|"4. SOCKS5 (:1080) для сервисов"| TgBot

    Router --> PiHole
    NPM --> Vault & Homarr & Forgejo & Grafana & Kuma & Dozzle & Media & Copyparty
    NodeExp --> Prom --> Grafana
    Kuma --> TgBot
```

---

## 🛠️ Стек технологий

* **ОС и контейнеризация:** Debian Linux (Trixie), Ubuntu 24.04 LTS (Border VPS), Docker, Docker Compose
* **Сети, VPN и маршрутизация:** `sing-box` (Trojan + TLS, встроенный WireGuard-мост `10.10.0.0/24`, Split Tunneling), Nginx Proxy Manager, Pi-hole (DNS)
* **Безопасность и PKI:** Локальный центр сертификации (`mkcert` CA с SAN), Vaultwarden, Hardening пограничного VPS (`UFW`, `Fail2Ban`, SSH на нестандартном порту строго по `ed25519`-ключам)
* **Мониторинг и Observability:** Prometheus, Node Exporter, Grafana, Uptime Kuma, кастомный Python Telegram-бот (`python-telegram-bot` + Docker SDK), Dozzle
* **DevOps и хранение данных:** Forgejo (self-hosted Git) + Renovate Bot, Samba (SMB), Syncthing, Copyparty, Navidrome, Beets

---

## 📦 Состав сервисов

| Категория | Сервис | Назначение | Локальный домен |
| :--- | :--- | :--- | :--- |
| **Сеть и туннели** | **sing-box (Home + Border)** | Единый VPN-шлюз (Trojan+TLS), WireGuard-мост для обхода CGNAT и локальный SOCKS5 | — |
| **Сеть и прокси** | **Pi-hole** | Локальный DNS-сервер и блокировка рекламы/трекеров на уровне сети | `homelab.pihole` |
| **Сеть и прокси** | **Nginx Proxy Manager** | Обратный прокси (Reverse Proxy) и терминация SSL/TLS | `homelab.npm` |
| **Безопасность** | **Vaultwarden** | Self-hosted сервер для хранения паролей и 2FA-токенов | `homelab.vault` |
| **DevOps / Git** | **Forgejo** | Локальный Git-хостинг с автоматическим обновлением зависимостей (Renovate) | `homelab.git` |
| **Управление** | **Homarr** | Стартовый дашборд с быстрым доступом ко всем сервисам | `homelab.homarr` |
| **Мониторинг** | **Uptime Kuma** | Проверка доступности сервисов, сертификатов и аптайма | `homelab.uptime-kuma` |
| **Мониторинг** | **Telegram Monitor Bot** | Бот на Python для опроса Uptime Kuma, ресурсов хоста и состояния Docker | — |
| **Мониторинг** | **Prometheus & Grafana** | Сбор time-series метрик (`Node Exporter`) и визуализация нагрузки сервера | `homelab.grafana` |
| **Логирование** | **Dozzle** | Веб-интерфейс для просмотра логов всех Docker-контейнеров в реальном времени | `homelab.dozzle` |
| **Файлы и заметки** | **Syncthing / Samba / Copyparty** | Синхронизация базы Obsidian, SMB-шара и веб-файловый менеджер | `homelab.sync` / `.upload` |
| **Медиа** | **Navidrome / Beets** | Стриминговый аудиосервер и автоматический каталогизатор музыки | `homelab.navidrome` |

---

## 🔒 Безопасность и управление конфигурациями

* **Защита периметра (Border VPS):** Пограничный узел работает с политикой `UFW default deny incoming` (открыты только нестандартный порт SSH, порт `8443/tcp` для Trojan и `51820/udp` для WireGuard-моста), вход от `root` и аутентификация по паролю полностью отключены.
* **Собственный центр сертификации (PKI):** Все внутренние сервисы и VPN-туннели защищены TLS-сертификатами, подписанными личным корневым ЦС (`mkcert CA`), установленным в системные хранилища клиентских устройств.
* **Защита секретов в Git:** Все `.env`-файлы, приватные ключи WireGuard/TLS, токены ботов и персистентные базы данных (`vw-data/`, `etc-pihole/`, `data/`) исключены через `.gitignore`. В репозитории хранятся только декларативные `compose.yaml` и обезличенные шаблоны `*.example.json`.

---

## 🚀 Быстрый старт (развёртывание сервиса)

Каждый сервис вынесен в отдельную директорию со своим `compose.yaml` и шаблоном переменных окружения / конфигурации:

```bash
# 1. Клонирование репозитория
git clone https://github.com
cd HomeLabProject/<имя_сервиса>

# 2. Настройка переменных окружения или конфига (при наличии .example)
cp .env.example .env
nano .env

# 3. Запуск контейнера в фоновом режиме
docker compose up -d
```

## Безопасность и история изменений

- [Журнал изменений](CHANGELOG.md)
- [Документация по безопасности](SECURITY.md)
