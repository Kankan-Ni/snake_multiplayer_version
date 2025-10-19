import socket
import threading
import json
import time
import random
from server_ui import *


class GameServer:
    def __init__(self, info='ui'):
        self.host = ''
        self.port = 5555
        self.version = '1.2.0'
        self.server_socket = None
        self.clients = []
        self.players = {}
        self.FPS = 0.1  # 每秒帧数
        self.last_time = None
        self.speed_round = False
        self.game_setting = {
            'num_player': 2,
            'respawn_time': 5,
            'game_time': 60,
            'tick_rate': 0.1,
            'initial_food': 15,
            'special_food_prob': 0.1,  # 概率
            'special_food_duration': 10,  # 秒
            'speed_limit': 3,
            'border_type': 'finite',  # 'finite' , 'infinite'
            'map_type': 'flat',  # 'flat', 'random'
            'ip_type': 'ipv4',  # 'ipv4', 'ipv6'
        }
        self.game_state = None
        self.INFO = info
        self.lock = threading.Lock()
        self.running = True

        # 启动服务器ui
        self.server_ui: ServerUI = ServerUI(self)
        self.server_ui.root.mainloop()

    def get_all_ip_addresses(self):
        """获取本机所有IP地址"""
        ip_list = ["127.0.0.1", "localhost"]

        # 添加本地回环地址

        try:
            # 方法1: 使用socket.gethostname()
            hostname = socket.gethostname()
            local_ip = socket.gethostbyname(hostname)
            if local_ip not in ip_list:
                ip_list.append(local_ip)

            # 方法2: 使用socket.getaddrinfo()
            addrinfo = socket.getaddrinfo(hostname, None)
            for addr in addrinfo:
                ip = addr[4][0]
                if ip not in ip_list and not ip.startswith('127.') and not ip.startswith('::'):
                    ip_list.append(ip)

        except Exception as e:
            print(f"获取IP地址时出错: {e}")

        return ip_list

    def print_connection_info(self):
        # 获取所有IP地址
        ip_addresses = self.get_all_ip_addresses()

        # 分类显示IP地址
        local_ips = [ip for ip in ip_addresses if ip.startswith('127.') or ip == 'localhost']
        lan_ips = [ip for ip in ip_addresses if
                   ip.startswith('192.168.') or ip.startswith('10.') or ip.startswith('172.')]
        other_ips = [ip for ip in ip_addresses if ip not in local_ips and ip not in lan_ips]

        if local_ips:
            if self.INFO == 'print':
                print("本地连接:", end='')
                for ip in local_ips:
                    print(f"{ip}", end=',')
                print()
            elif self.INFO == 'ui':
                self.server_ui.print_info('本地连接:')
                for ip in local_ips:
                    self.server_ui.print_info(f"{ip}\n")

        if lan_ips:
            if self.INFO == 'print':
                print("局域网连接:", end='')
                for ip in lan_ips:
                    print(f"{ip}", end=',')
                    print()
            elif self.INFO == 'ui':
                self.server_ui.print_info('局域网连接:')
                for ip in lan_ips:
                    self.server_ui.print_info(f"{ip}\n")

        if other_ips:
            if self.INFO == 'print':
                print("ipv6连接:", end='')
                for ip in other_ips:
                    print(f"{ip}", end=',')
                    print()
            elif self.INFO == 'ui':
                self.server_ui.print_info('其他连接:')
                for ip in other_ips:
                    self.server_ui.print_info(f"{ip}\n")

    def get_serializable_game_state(self):
        """创建可序列化的游戏状态"""
        state = {
            'phase': self.game_state['phase'],
            'players': {},
            'food': self.game_state['food'],
            'game_time': self.game_state['game_time'],
            'start_time': self.game_state['start_time'],
            'special_food_position': self.game_state['special_food_position'],
            'special_food_time': self.game_state['special_food_time'],
            'red_score': self.game_state['red_score'],
            'blue_score': self.game_state['blue_score'],
            'border_type': self.game_setting['border_type'],
        }

        # 只复制可序列化的玩家数据
        for player_id, player in self.players.items():
            state['players'][player_id] = {
                'id': player['id'],
                'team': player['team'],
                'ready': player['ready'],
                'snake': player['snake'],
                'direction': player['direction'],
                'alive': player['alive'],
                'respawn_timer': player['respawn_timer'],
            }

        return state

    def start(self):
        self.running = True
        if self.game_setting['ip_type'] == 'ipv4':
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        elif self.game_setting['ip_type'] == 'ipv6':
            self.server_socket = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        self.game_state = {
            'phase': 'lobby',  # 'lobby', 'game', 'result'
            'players': {},
            'food': [],
            'game_time': self.game_setting['game_time'],
            'start_time': None,
            'special_food_position': None,
            'special_food_time': None,
            'red_score': 0,
            'blue_score': 0,
        }

        try:
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(8)

            # 打印连接信息
            self.print_connection_info()

            # 启动游戏状态广播线程
            broadcast_thread = threading.Thread(target=self.broadcast_game_state)
            broadcast_thread.daemon = True
            broadcast_thread.start()

            # 接受客户端连接
            while self.running:
                client_socket, address = self.server_socket.accept()

                # 为新客户端分配ID
                player_id = 1
                while player_id in self.players.keys():
                    player_id += 1

                self.clients.append(client_socket)

                if self.INFO == 'print':
                    print(f"玩家{player_id}来自: {address}")
                elif self.INFO == 'ui':
                    self.server_ui.print_info(f"玩家{player_id}来自: {address}\n")

                player_id_json = json.dumps({
                    'type': 'player_id',
                    'data': player_id
                })
                client_socket.send(player_id_json.encode('utf-8'))

                # 初始化玩家数据
                with self.lock:
                    self.players[player_id] = {
                        'id': player_id,
                        'socket': client_socket,
                        'address': address,
                        'team': None,
                        'ready': False,
                        'snake': [],
                        'direction': 'none',
                        'last_direction': 'none',
                        'alive': True,
                        'respawn_timer': 0,
                        'speed_up': False,
                        'speed_time': 0,
                    }

                # 为每个客户端启动处理线程
                client_thread = threading.Thread(target=self.handle_client, args=(player_id,))
                client_thread.daemon = True
                client_thread.start()

        except OSError:
            pass

        except Exception as e:
            if self.INFO == 'print':
                print(f"服务器错误: {e}")
            elif self.INFO == 'ui':
                self.server_ui.print_info(f"服务器错误: {e}\n")

        finally:
            self.server_socket.close()

    def handle_client(self, player_id):
        client_socket = self.players[player_id]['socket']

        try:
            while self.running:
                data = client_socket.recv(1024).decode('utf-8')
                if not data:
                    break

                message = json.loads(data)
                self.process_message(player_id, message)

        except Exception as e:
            if self.INFO == 'print':
                print(f"处理客户端 {player_id} 时出错: {e}")
            elif self.INFO == 'ui':
                self.server_ui.print_info(f"处理客户端 {player_id} 时出错: {e}\n")
        finally:
            self.remove_client(player_id)
            if not self.players:
                self.last_time = None
                self.game_state = {
                    'phase': 'lobby',  # 'lobby', 'game', 'result'
                    'players': {},
                    'food': [],
                    'game_time': self.game_setting['game_time'],
                    'start_time': None,
                    'special_food_position': None,
                    'special_food_time': None,
                    'red_score': 0,
                    'blue_score': 0,
                }
                if self.INFO == 'print':
                    print("所有玩家已离开，游戏已重置")
                elif self.INFO == 'ui':
                    self.server_ui.print_info("所有玩家已离开，游戏已重置\n")

    def process_message(self, player_id, message):
        msg_type = message.get('type')

        with self.lock:
            if msg_type == 'join_team':
                team = message.get('team')
                if team in ['red', 'blue']:
                    # 检查队伍人数是否已满
                    team_count = sum(1 for p in self.players.values() if p['team'] == team)
                    if team_count < int(self.game_setting['num_player'] // 2):
                        self.players[player_id]['team'] = team
                        self.players[player_id]['ready'] = False
                        if self.INFO == 'print':
                            print(f"玩家 {player_id} 加入了 {team} 队")
                        elif self.INFO == 'ui':
                            self.server_ui.print_info(f"玩家 {player_id} 加入了 {team} 队\n")

            elif msg_type == 'toggle_ready':
                if self.players[player_id]['team']:
                    self.players[player_id]['ready'] = not self.players[player_id]['ready']
                    if self.INFO == 'print':
                        print(f"玩家 {player_id} {'准备' if self.players[player_id]['ready'] else '取消准备'}")
                    elif self.INFO == 'ui':
                        self.server_ui.print_info(f"玩家 {player_id} {'准备' if self.players[player_id]['ready'] else '取消准备'}\n")

                # 检查是否所有玩家都已准备
                if self.game_state['phase'] == 'lobby':
                    ready_players = [p for p in self.players.values() if p['ready']]
                    if len(ready_players) == self.game_setting['num_player']:
                        self.start_game()
                        for play_id, player in self.players.items():
                            player['ready'] = False

            elif msg_type == 'change_direction':
                new_direction = message.get('direction')
                self.players[player_id]['direction'] = new_direction
                # 防止反向移动已经加入蛇的移动

            elif msg_type == 'speed_up':
                new_speed = message.get('speed')
                self.players[player_id]['speed_up'] = new_speed  # True or False
                if new_speed:
                    self.players[player_id]['speed_time'] = 0

            elif msg_type == 'exit_team':
                self.players[player_id]['team'] = None
                self.players[player_id]['ready'] = False
                if self.INFO == 'print':
                    print(f"玩家 {player_id} 离开了队伍")
                elif self.INFO == 'ui':
                    self.server_ui.print_info(f"玩家 {player_id} 离开了队伍\n")

    def start_game(self):
        if self.INFO == 'print':
            print("游戏开始!")
        elif self.INFO == 'ui':
            self.server_ui.print_info("游戏开始!\n")

        # 初始化游戏状态
        self.game_state['phase'] = 'waiting'
        self.game_state['food'] = []
        self.game_state['special_food_position'] = None
        self.game_state['special_food_time'] = 0
        self.game_state['red_score'] = 0
        self.game_state['blue_score'] = 0
        self.speed_round = False  # 慢速时刻

        # 初始化蛇的位置
        spawn_positions = {
            'red': [(5, 5), (5, 10), (10, 5), (10, 10)],
            'blue': [(35, 35), (35, 30), (30, 35), (30, 30)]
        }

        for player_id, player in self.players.items():
            team = player['team']
            if team in spawn_positions:
                # 为队伍中的每个玩家分配不同的初始位置
                team_players = [p for p in self.players.values() if p['team'] == team]
                player_index = team_players.index(player)
                start_pos = spawn_positions[team][player_index]

                # 初始化蛇
                player['snake'] = [start_pos]
                player['alive'] = True
                player['direction'] = 'none'
                player['respawn_timer'] = 0

        # 生成初始食物
        self.generate_food(self.game_setting['initial_food'])

    def generate_food(self, count):
        existing_segments = []
        for player in self.players.values():
            existing_segments.extend(player.get('snake', []))

        i = 0
        while i < count:
            x = random.randint(0, 39)
            y = random.randint(0, 39)
            if (x, y) not in existing_segments and (x, y) not in self.game_state['food']:
                self.game_state['food'].append((x, y))
                i += 1

    def generate_special_food(self):
        existing_segments = []
        existing_segments.extend(self.game_state['food'])
        for player in self.players.values():
            existing_segments.extend(player.get('snake', []))

        while 1:
            x = random.randint(0, 39)
            y = random.randint(0, 39)
            if (x, y) not in existing_segments:
                self.game_state['special_food_position'] = (x, y)
                self.game_state['special_food_time'] = 10
                break

    def update_game(self):
        if self.game_state['phase'] == 'lobby':
            return

        if self.game_state['phase'] == 'waiting':
            if not self.last_time:
                self.last_time = time.time()
                self.game_state['game_time'] = 3
            else:
                time_tick = time.time() - self.last_time
                if time_tick >= self.FPS - 1e-5:
                    self.game_state['game_time'] -= self.FPS
                    self.last_time = time.time()

            if self.game_state['game_time'] <= 1e-5:
                self.game_state['phase'] = 'game'
                self.game_state['start_time'] = time.time()
                self.last_time = time.time()
            return

        # 更新游戏时间
        elapsed_time = time.time() - self.game_state['start_time']
        self.game_state['game_time'] = max(-5, self.game_setting['game_time'] - int(elapsed_time))

        # 检查游戏是否结束
        if self.game_state['game_time'] <= -5 and self.game_state['phase'] == 'result':
            self.game_state = {
                'phase': 'lobby',  # 'lobby', 'game', 'result'
                'players': {},
                'food': [],
                'game_time': self.game_setting['game_time'],
                'start_time': None,
                'special_food_position': None,
                'special_food_time': None,
                'red_score': 0,
                'blue_score': 0,
            }
            return

        if self.game_state['phase'] == 'game':
            if self.game_state['game_time'] <= 0:
                self.end_game()
            else:
                # 更新蛇的位置
                time_tick = time.time() - self.last_time
                if time_tick >= self.game_setting['tick_rate']:
                    self.last_time = time.time()

                    # 更新特殊食物
                    if self.game_state['special_food_time']:
                        self.game_state['special_food_time'] -= time_tick
                        if self.game_state['special_food_time'] <= 0:
                            self.game_state['special_food_position'] = None
                    else:
                        if random.random() < self.game_setting['special_food_prob'] * self.game_setting['tick_rate']:
                            self.generate_special_food()

                    # 更新蛇的行为
                    with (self.lock):
                        for player_id, player in self.players.items():
                            if not player['alive']:
                                # 处理复活计时器
                                if player['respawn_timer'] > 0:
                                    player['respawn_timer'] -= self.game_setting['tick_rate']

                                if player['respawn_timer'] <= 0:
                                    self.respawn_player(player_id)
                                continue

                            # 如果活着处理加速，每加速speed_limit秒，去除蛇的尾部
                            else:
                                if player['speed_up']:
                                    if player['speed_time'] % self.game_setting['speed_limit'] <= time_tick:
                                        if len(player['snake']) == 1:
                                            player['speed_up'] = False
                                        else:
                                            player['snake'].pop()
                                    player['speed_time'] += time_tick

                            # 检测蛇的方向的改变
                            new_direction = player['direction']
                            last_direction = player['last_direction']

                            # 快速蛇行动或慢速蛇在慢速回合行动
                            if player['speed_up'] or (self.speed_round and not player['speed_up']):
                                if (new_direction == 'up' and last_direction == 'down') or \
                                        (new_direction == 'down' and last_direction == 'up') or \
                                        (new_direction == 'left' and last_direction == 'right') or \
                                        (new_direction == 'right' and last_direction == 'left'):  # 禁止掉头
                                    player['direction'] = last_direction
                                else:
                                    player['last_direction'] = new_direction

                                # 移动蛇
                                head_x, head_y = player['snake'][0]
                                direction = player['direction']

                                if direction == 'up':
                                    new_head = (head_x, head_y - 1)
                                elif direction == 'down':
                                    new_head = (head_x, head_y + 1)
                                elif direction == 'left':
                                    new_head = (head_x - 1, head_y)
                                elif direction == 'right':
                                    new_head = (head_x + 1, head_y)
                                elif direction == 'none':
                                    continue
                                # 检查边界
                                if new_head[0] < 0 or new_head[0] >= 40 or new_head[1] < 0 or new_head[1] >= 40:
                                    if self.game_setting['border_type'] == 'finite':
                                        self.kill_player(player_id)
                                        continue
                                    elif self.game_setting['border_type'] == 'infinite':
                                        if new_head[0] < 0:
                                            new_head = (39, new_head[1])
                                        elif new_head[0] >= 40:
                                            new_head = (0, new_head[1])
                                        elif new_head[1] < 0:
                                            new_head = (new_head[0], 39)
                                        elif new_head[1] >= 40:
                                            new_head = (new_head[0], 0)

                                # 检查是否撞到自己
                                if new_head in player['snake']:
                                    self.kill_player(player_id)
                                    continue

                                # 检查是否撞到其他玩家
                                generate_flag = 1  # 头碰头检测
                                for other_id, other_player in self.players.items():
                                    if other_id != player_id and other_player['alive']:
                                        other_direction = other_player['direction']
                                        other_x, other_y = other_player['snake'][0]
                                        # 判断是否碰撞到玩家的蛇头
                                        if new_head == other_player['snake'][0]:
                                            # 如果方向相反，删除蛇头
                                            if (direction == 'up' and other_direction == 'down') or \
                                                    (direction == 'down' and other_direction == 'up') or \
                                                    (direction == 'left' and other_direction == 'right') or \
                                                    (direction == 'right' and other_direction == 'left'):
                                                generate_flag = 0
                                                if len(player['snake']) == 1:
                                                    if self.players[other_id]['team'] == 'red':
                                                        self.game_state['red_score'] += 1
                                                    elif self.players[other_id]['team'] == 'blue':
                                                        self.game_state['blue_score'] += 1
                                                    self.kill_player(player_id)
                                                if len(other_player['snake']) == 1:
                                                    if self.players[player_id]['team'] == 'red':
                                                        self.game_state['red_score'] += 1
                                                    elif self.players[player_id]['team'] == 'blue':
                                                        self.game_state['blue_score'] += 1
                                                    self.kill_player(other_id)

                                            elif direction != 'none' and other_direction == "none":
                                                if self.players[player_id]['team'] == 'red':
                                                    self.game_state['red_score'] += 1
                                                elif self.players[player_id]['team'] == 'blue':
                                                    self.game_state['blue_score'] += 1
                                                self.kill_player(other_id)

                                            # 如果非以上情况，蛇自身死
                                            else:
                                                if self.players[other_id]['team'] == 'red':
                                                    self.game_state['red_score'] += 1
                                                elif self.players[other_id]['team'] == 'blue':
                                                    self.game_state['blue_score'] += 1
                                                self.kill_player(player_id)
                                                break

                                        # 判断是否碰撞到玩家的蛇身
                                        if len(other_player['snake']) > 1:
                                            if new_head in other_player['snake'][1:]:
                                                if self.players[other_id]['team'] == 'red':
                                                    self.game_state['red_score'] += 1
                                                elif self.players[other_id]['team'] == 'blue':
                                                    self.game_state['blue_score'] += 1
                                                self.kill_player(player_id)
                                                break
                                        # 判断是否碰撞到玩家未来的蛇头
                                        if other_direction == 'up':
                                            other_head = (other_x, other_y - 1)
                                        elif other_direction == 'down':
                                            other_head = (other_x, other_y + 1)
                                        elif other_direction == 'left':
                                            other_head = (other_x - 1, other_y)
                                        elif other_direction == 'right':
                                            other_head = (other_x + 1, other_y)
                                        elif other_direction == 'none':
                                            continue

                                        # 快速回合快速蛇检测快速蛇，慢速回合都检测
                                        if (not self.speed_round and player['speed_up'] and other_player['speed_up']) or \
                                                self.speed_round:
                                            if new_head == other_head:
                                                generate_flag = 0
                                                if len(player['snake']) == 1:
                                                    if self.players[other_id]['team'] == 'red':
                                                        self.game_state['red_score'] += 1
                                                    elif self.players[other_id]['team'] == 'blue':
                                                        self.game_state['blue_score'] += 1
                                                    self.kill_player(player_id)
                                                if len(other_player['snake']) == 1:
                                                    if self.players[player_id]['team'] == 'red':
                                                        self.game_state['red_score'] += 1
                                                    elif self.players[player_id]['team'] == 'blue':
                                                        self.game_state['blue_score'] += 1
                                                    self.kill_player(other_id)

                                else:  # 没有撞到其他玩家
                                    # 移动蛇
                                    if generate_flag:
                                        player['snake'].insert(0, new_head)

                                        # 检查是否吃到食物
                                        if new_head in self.game_state['food']:
                                            self.game_state['food'].remove(new_head)
                                            # 生成新食物
                                            self.generate_food(1)

                                        # 检测吃到特殊食物
                                        elif new_head == self.game_state['special_food_position']:
                                            if player['team'] == 'red':
                                                self.game_state['red_score'] += int(self.game_state['special_food_time']) + 1
                                            elif player['team'] == 'blue':
                                                self.game_state['blue_score'] += int(self.game_state['special_food_time']) + 1

                                            self.game_state['special_food_position'] = None
                                            self.game_state['special_food_time'] = None

                                        else:
                                            # 如果没有吃到食物，移除尾部
                                            if player['alive']:
                                                player['snake'].pop()
                                    # 头碰头也移除尾部
                                    else:
                                        if player['alive']:
                                            player['snake'].pop()

                self.speed_round = not self.speed_round

    def kill_player(self, player_id):
        self.players[player_id]['alive'] = False
        self.players[player_id]['snake'] = []
        self.players[player_id]['respawn_timer'] = self.game_setting['respawn_time']

    def respawn_player(self, player_id):
        player = self.players[player_id]
        team = player['team']

        # 寻找安全的复活位置
        all_snake_positions = []
        for p in self.players.values():
            if p['alive']:
                all_snake_positions.extend(p['snake'])

        # 团队复活区域
        if team == 'red':
            spawn_area = [(x, y) for x in range(20) for y in range(20)]
        else:  # blue
            spawn_area = [(x, y) for x in range(20, 40) for y in range(20, 40)]

        # 随机尝试复活位置
        random.shuffle(spawn_area)
        for pos in spawn_area:
            if pos not in all_snake_positions:
                player['snake'] = [pos]
                player['alive'] = True
                player['direction'] = 'none'
                break

    def end_game(self):
        self.game_state['phase'] = 'result'
        self.last_time = None

        # 计算队伍得分
        red_score = sum(len(p['snake']) for p in self.players.values() if p['team'] == 'red') + self.game_state['red_score']
        blue_score = sum(len(p['snake']) for p in self.players.values() if p['team'] == 'blue') + self.game_state['blue_score']

        if self.INFO == 'print':
            print(f"游戏结束! 红队: {red_score}, 蓝队: {blue_score}")
        elif self.INFO == 'ui':
            self.server_ui.print_info(f"游戏结束! 红队: {red_score}, 蓝队: {blue_score}\n")

    def broadcast_game_state(self):
        while self.running:
            self.update_game()

            with self.lock:
                # 使用可序列化的游戏状态
                serializable_state = self.get_serializable_game_state()
                game_state_json = json.dumps({
                    'type': 'game_state',
                    'data': serializable_state
                })

                # 发送给所有客户端
                for client in self.clients:
                    try:
                        client.send(game_state_json.encode('utf-8'))
                    except:
                        pass

            time.sleep(self.FPS)

    def remove_client(self, player_id):
        if player_id in self.players:
            client_socket = self.players[player_id]['socket']
            if client_socket in self.clients:
                self.clients.remove(client_socket)

            with self.lock:
                if player_id in self.players:
                    del self.players[player_id]

            client_socket.close()
            if self.INFO == 'print':
                print(f"玩家 {player_id} 断开连接")
            elif self.INFO == 'ui':
                self.server_ui.print_info(f"玩家 {player_id} 断开连接\n")

    def stop_server(self):
        self.running = False
        self.server_socket.close()

        player_ids = list(self.players.keys())
        for player_id in player_ids:
            self.remove_client(player_id)

        if self.INFO == 'print':
            print("服务器已停止")
        elif self.INFO == 'ui':
            self.server_ui.print_info("服务器已停止\n")


if __name__ == "__main__":
    server = GameServer()
