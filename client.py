import pygame
import socket
import json
import threading
import time
import os
import pyperclip

# 游戏常量
WIDTH, HEIGHT = 800, 702
GRID_SIZE = 15
GRID_WIDTH = 40
GRID_HEIGHT = 40

# 计算游戏区域位置，使其居中
GAME_AREA_LEFT = (WIDTH - GRID_WIDTH * GRID_SIZE) // 2
GAME_AREA_TOP = 100

# 颜色定义
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
BLUE = (0, 0, 255)
GREEN = (0, 255, 0)
YELLOW = (255, 255, 0)
GRAY = (128, 128, 128)
LIGHT_GREEN = (100, 255, 100)
DARK_RED = (180, 0, 0)
DARK_BLUE = (0, 0, 180)
DARK_GREEN = (0, 100, 0)
ORANGE = (255, 165, 0)


class SnakeGameClient:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("多人贪吃蛇")
        self.clock = pygame.time.Clock()

        # 初始化字体
        self.font = self.init_chinese_font(24)
        self.large_font = self.init_chinese_font(36)

        self.socket = None
        self.game_state = None
        self.player_id = None
        self.running = True
        self.connection_status = "正在初始化..."
        self.version = '1.2.0'

        # 显示连接界面
        self.show_connection_screen()

    def init_chinese_font(self, size):
        """初始化中文字体"""
        font_paths = [
            "C:/Windows/Fonts/simhei.ttf",
            "C:/Windows/Fonts/simsun.ttc",
            "C:/Windows/Fonts/msyh.ttc",
            "/System/Library/Fonts/PingFang.ttc",
            "fonts/simhei.ttf",
            "simhei.ttf"
        ]

        for font_path in font_paths:
            if os.path.exists(font_path):
                try:
                    return pygame.font.Font(font_path, size)
                except:
                    continue

        return pygame.font.Font(None, size)

    def show_connection_screen(self):
        """显示服务器连接界面"""
        input_text = ""
        connecting = False
        selected_server = None

        # 常见服务器IP列表
        common_servers = [
            "127.0.0.1",  # 本地回环
            "localhost",  # 本地主机
        ]

        while self.running and not connecting:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    return

                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN and input_text.strip():
                        selected_server = input_text.strip()
                        connecting = True
                    if event.key == pygame.K_v and (event.mod & pygame.KMOD_CTRL):
                        input_text += pyperclip.paste()
                    elif event.key == pygame.K_BACKSPACE:
                        input_text = input_text[:-1]
                    else:
                        if event.unicode.isprintable() and event.unicode in '0123456789.abcdefghijklmnopqrstuvwxyz:':
                            input_text += event.unicode

                elif event.type == pygame.MOUSEBUTTONDOWN:
                    mouse_pos = pygame.mouse.get_pos()

                    # 检查快速连接按钮
                    for i, server in enumerate(common_servers):
                        button_rect = pygame.Rect(200, 300 + i * 60, 400, 50)
                        if button_rect.collidepoint(mouse_pos):
                            selected_server = server
                            connecting = True

                    # 检查手动连接按钮
                    connect_button = pygame.Rect(300, 530, 200, 50)
                    if connect_button.collidepoint(mouse_pos) and input_text.strip():
                        selected_server = input_text.strip()
                        connecting = True

            # 绘制连接界面
            self.screen.fill((30, 30, 60))

            # 标题
            title = self.large_font.render("连接服务器", True, WHITE)
            self.screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 50))

            # 快速连接区域
            quick_title = self.font.render("快速连接:", True, WHITE)
            self.screen.blit(quick_title, (200, 250))

            for i, server in enumerate(common_servers):
                button_rect = pygame.Rect(200, 300 + i * 60, 400, 50)
                pygame.draw.rect(self.screen, (70, 70, 120), button_rect)
                pygame.draw.rect(self.screen, (100, 100, 180), button_rect, 2)

                server_text = self.font.render(server, True, WHITE)
                self.screen.blit(server_text, (WIDTH // 2 - server_text.get_width() // 2, 315 + i * 60))

            # 手动输入区域
            manual_title = self.font.render("手动输入服务器IP:", True, WHITE)
            self.screen.blit(manual_title, (200, 450))

            input_rect = pygame.Rect(200, 480, 400, 40)
            pygame.draw.rect(self.screen, (50, 50, 50), input_rect)
            pygame.draw.rect(self.screen, (100, 100, 180), input_rect, 2)

            input_surface = self.font.render(input_text, True, WHITE)
            self.screen.blit(input_surface, (210, 485))

            # 连接按钮
            connect_button = pygame.Rect(300, 530, 200, 50)
            pygame.draw.rect(self.screen, (0, 150, 0), connect_button)
            connect_text = self.font.render("连接", True, WHITE)
            self.screen.blit(connect_text, (WIDTH // 2 - connect_text.get_width() // 2, 545))

            # 开发者信息
            developer_info = self.font.render(f"开发: 贺轩翥  版本 {self.version}", True, WHITE)
            self.screen.blit(developer_info, (WIDTH // 2 - developer_info.get_width() // 2, 670))

            pygame.display.flip()
            self.clock.tick(60)

        if selected_server and connecting:
            self.connect_to_server(selected_server)

    def connect_to_server(self, server_ip):
        """连接到指定服务器"""
        try:
            print(f"正在连接 {server_ip}:5555...")

            # 创建socket
            if ':' in server_ip:
                # ipv6连接
                self.socket = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
            else:
                # ipv4连接
                self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((server_ip, 5555))

            self.connection_status = "已连接到服务器"
            print("成功连接到服务器!")

            # 进入游戏主循环
            self.run_game()

        except Exception as e:
            print(f"连接服务器失败: {e}")
            self.connection_status = f"连接失败: {e}"
            # 返回连接界面
            self.show_connection_screen()

    def receive_data(self):
        """接收服务器数据"""
        try:
            data = self.socket.recv(4096).decode('utf-8')

            message = json.loads(data)
            if message['type'] == 'game_state':
                self.game_state = message['data']

            elif message['type'] == 'player_id':
                if self.player_id is None:
                    self.player_id = str(message['data'])
                    print(f"分配的玩家ID: {self.player_id}")

        except ConnectionResetError as e:
            if str(e) == '[WinError 10054] 远程主机强迫关闭了一个现有的连接。':
                self.player_id = None
                raise OSError("服务器已断开连接")
            else:
                print(f"接收数据错误: {e}")

        except Exception as e:
            print(f"接收数据错误: {e}")

    def run_game(self):
        """游戏主循环"""

        while self.running:
            self.receive_data()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False

                elif event.type == pygame.KEYDOWN:
                    # 改变方向
                    if self.game_state and self.game_state['phase'] == 'game':
                        if event.key == pygame.K_UP or event.key == pygame.K_w:
                            self.send_message({'type': 'change_direction', 'direction': 'up'})
                        elif event.key == pygame.K_DOWN or event.key == pygame.K_s:
                            self.send_message({'type': 'change_direction', 'direction': 'down'})
                        elif event.key == pygame.K_LEFT or event.key == pygame.K_a:
                            self.send_message({'type': 'change_direction', 'direction': 'left'})
                        elif event.key == pygame.K_RIGHT or event.key == pygame.K_d:
                            self.send_message({'type': 'change_direction', 'direction': 'right'})

                    # 蛇加速
                    if self.game_state and self.game_state['phase'] == 'game':
                        if event.key == pygame.K_SPACE:
                            self.send_message({'type': 'speed_up', 'speed': True})

                elif event.type == pygame.KEYUP:
                    # 蛇减速
                    if self.game_state and self.game_state['phase'] == 'game':
                        if event.key == pygame.K_SPACE:
                            self.send_message({'type': 'speed_up', 'speed': False})

                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if self.game_state and self.game_state['phase'] == 'lobby':
                        mouse_pos = pygame.mouse.get_pos()

                        # 检查红队按钮
                        red_button = pygame.Rect(180, 370, 120, 50)
                        if red_button.collidepoint(mouse_pos):
                            self.send_message({'type': 'join_team', 'team': 'red'})

                        # 检查蓝队按钮
                        blue_button = pygame.Rect(500, 370, 120, 50)
                        if blue_button.collidepoint(mouse_pos):
                            self.send_message({'type': 'join_team', 'team': 'blue'})

                        # 检查准备按钮
                        ready_button = pygame.Rect(350, 450, 100, 50)
                        if ready_button.collidepoint(mouse_pos):
                            self.send_message({'type': 'toggle_ready'})

                        # 检查退出队伍按钮
                        exit_team_button = pygame.Rect(340, 370, 120, 50)
                        if exit_team_button.collidepoint(mouse_pos):
                            self.send_message({'type': 'exit_team'})

            # 绘制游戏界面
            self.screen.fill(BLACK)

            if self.game_state:
                phase = self.game_state.get('phase', 'lobby')

                if phase == 'lobby':
                    self.draw_lobby()
                elif phase == 'game':
                    self.draw_game()
                elif phase == 'result':
                    self.draw_result()
                elif phase == 'waiting':
                    self.draw_waiting()

            else:
                # 显示连接状态
                waiting_text = self.large_font.render("等待服务器数据...", True, WHITE)
                self.screen.blit(waiting_text, (WIDTH // 2 - waiting_text.get_width() // 2, HEIGHT // 2))

            pygame.display.flip()
            self.clock.tick(50)

        # 清理资源
        if self.socket:
            self.socket.close()
        pygame.quit()

    def send_message(self, message):
        """发送消息到服务器"""
        try:
            self.socket.send(json.dumps(message).encode('utf-8'))
        except Exception as e:
            print(f"发送消息错误: {e}")

    def draw_lobby(self):
        """绘制大厅界面"""
        # 绘制标题
        title = self.large_font.render("多人贪吃蛇 - 队伍选择", True, WHITE)
        self.screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 50))

        # 绘制队伍区域
        pygame.draw.rect(self.screen, RED, (100, 150, 300, 200), 2)
        pygame.draw.rect(self.screen, BLUE, (400, 150, 300, 200), 2)

        red_title = self.large_font.render("红队", True, RED)
        blue_title = self.large_font.render("蓝队", True, BLUE)
        self.screen.blit(red_title, (220, 160))
        self.screen.blit(blue_title, (520, 160))

        # 绘制玩家信息
        if self.game_state:
            red_players = []
            blue_players = []

            # 确保正确处理玩家数据
            for player_data in self.game_state['players'].values():
                team = player_data.get('team')
                if team == 'red':
                    red_players.append(player_data)
                elif team == 'blue':
                    blue_players.append(player_data)

            # 显示红队玩家
            for i, player in enumerate(red_players):
                color = GREEN if player.get('ready', False) else WHITE
                player_text = self.font.render(f"玩家 {player['id']}", True, color)
                self.screen.blit(player_text, (150, 200 + i * 40))

            # 显示蓝队玩家
            for i, player in enumerate(blue_players):
                color = GREEN if player.get('ready', False) else WHITE
                player_text = self.font.render(f"玩家 {player['id']}", True, color)
                self.screen.blit(player_text, (450, 200 + i * 40))

        # 绘制队伍选择按钮
        pygame.draw.rect(self.screen, RED, (180, 370, 120, 50))
        pygame.draw.rect(self.screen, BLUE, (500, 370, 120, 50))

        red_button_text = self.font.render("加入红队", True, WHITE)
        blue_button_text = self.font.render("加入蓝队", True, WHITE)
        self.screen.blit(red_button_text, (190, 380))
        self.screen.blit(blue_button_text, (510, 380))

        # 绘制准备按钮
        pygame.draw.rect(self.screen, GREEN, (350, 450, 100, 50))
        ready_text = self.font.render("准备", True, WHITE)
        self.screen.blit(ready_text, (375, 465))

        # 绘制退出队伍按钮
        pygame.draw.rect(self.screen, GRAY, (340, 370, 120, 50))
        exit_text = self.font.render("退出队伍", True, WHITE)
        self.screen.blit(exit_text, (355, 380))

        # 绘制游戏信息
        game_time_text = self.font.render(f"游戏时间: {self.game_state.get('game_time', 0)}s", True, WHITE)
        self.screen.blit(game_time_text, (20, 600))
        border_type_text = self.font.render(f"边界类型: {self.game_state.get('border_type', 'finite')}", True, WHITE)
        self.screen.blit(border_type_text, (20, 630))

        # 绘制游戏规则
        rule1_text = self.font.render("方向键/WASD移动", True, WHITE)
        self.screen.blit(rule1_text, (580, 600))
        rule2_text = self.font.render("空格键加速", True, WHITE)
        self.screen.blit(rule2_text, (580, 630))

        id_text = self.font.render(f"玩家ID: {self.player_id}", True, WHITE)
        self.screen.blit(id_text, (WIDTH // 2 - id_text.get_width() // 2, 550))
        # 显示当前队伍
        if self.player_id in self.game_state['players']:
            my_player = self.game_state['players'][self.player_id]
            my_team = my_player.get('team')
            if my_team:
                team_text = self.font.render(f"你的队伍: {my_team}", True, WHITE)
                self.screen.blit(team_text, (WIDTH // 2 - team_text.get_width() // 2, 600))

    def draw_waiting(self):
        """绘制等待界面"""
        wait_time = self.game_state.get('game_time', 0)
        waiting_text = self.large_font.render(f"倒计时：{int(wait_time) + 1}", True, WHITE)
        self.screen.blit(waiting_text, (WIDTH // 2 - waiting_text.get_width() // 2, HEIGHT // 2))

    def draw_game(self):
        """绘制游戏界面"""
        # 绘制游戏区域 - 更明显的边界
        game_area = pygame.Rect(GAME_AREA_LEFT - 3, GAME_AREA_TOP - 3, GRID_WIDTH * GRID_SIZE + 6,
                                GRID_HEIGHT * GRID_SIZE + 6)
        pygame.draw.rect(self.screen, WHITE, game_area, 3)  # 增加边框宽度

        # 绘制网格线，使边界更清晰
        for i in range(GRID_WIDTH + 1):
            pygame.draw.line(self.screen, GRAY,
                             (GAME_AREA_LEFT + i * GRID_SIZE, GAME_AREA_TOP),
                             (GAME_AREA_LEFT + i * GRID_SIZE, GAME_AREA_TOP + GRID_HEIGHT * GRID_SIZE), 1)
        for i in range(GRID_HEIGHT + 1):
            pygame.draw.line(self.screen, GRAY,
                             (GAME_AREA_LEFT, GAME_AREA_TOP + i * GRID_SIZE),
                             (GAME_AREA_LEFT + GRID_WIDTH * GRID_SIZE, GAME_AREA_TOP + i * GRID_SIZE), 1)

        # 绘制食物
        if self.game_state and 'food' in self.game_state:
            for food_pos in self.game_state['food']:
                x, y = food_pos
                pygame.draw.rect(self.screen, YELLOW,
                                 (GAME_AREA_LEFT + x * GRID_SIZE, GAME_AREA_TOP + y * GRID_SIZE,
                                  GRID_SIZE, GRID_SIZE))

        # 绘制特殊食物
        if self.game_state and 'special_food_position' in self.game_state:
            special_food_pos = self.game_state['special_food_position']
            if special_food_pos:
                x, y = special_food_pos

                segment_rect = (GAME_AREA_LEFT + x * GRID_SIZE, GAME_AREA_TOP + y * GRID_SIZE,
                                GRID_SIZE, GRID_SIZE)
                pygame.draw.rect(self.screen, ORANGE, segment_rect)

                special_food_time = int(self.game_state['special_food_time']) + 1
                special_food_time_text = self.font.render(f"特殊食物剩余{special_food_time}秒", True, WHITE)
                self.screen.blit(special_food_time_text, (WIDTH // 2 - special_food_time_text.get_width() // 2, 10))

                if int(2 * self.game_state['special_food_time']) % 2 == 0:
                    segment_rect1 = (GAME_AREA_LEFT + x * GRID_SIZE-2, GAME_AREA_TOP + y * GRID_SIZE-2,
                                    GRID_SIZE+2, GRID_SIZE+2)
                    pygame.draw.rect(self.screen, WHITE, segment_rect1, 2)
        # 绘制蛇
        if self.game_state and 'players' in self.game_state:
            for player_id, player in self.game_state['players'].items():
                if not player.get('alive', True):
                    continue

                # 选择颜色
                if player_id == self.player_id:
                    # 当前玩家使用特殊颜色和边框
                    color = LIGHT_GREEN
                    border_color = WHITE
                else:
                    # 其他玩家使用队伍颜色
                    if player.get('team') == 'red':
                        color = DARK_RED
                    else:
                        color = DARK_BLUE
                    border_color = None

                # 绘制蛇身
                head_flag = 1
                for segment in player.get('snake', []):
                    x, y = segment
                    segment_rect = pygame.Rect(
                        GAME_AREA_LEFT + x * GRID_SIZE,
                        GAME_AREA_TOP + y * GRID_SIZE,
                        GRID_SIZE, GRID_SIZE
                    )

                    # 绘制蛇身主体
                    pygame.draw.rect(self.screen, color, segment_rect)

                    if player_id == self.player_id and head_flag:
                        pygame.draw.rect(self.screen, border_color, segment_rect, 2)  # 边框宽度为2
                        head_flag = 0

        # 绘制游戏信息
        if self.game_state:
            time_text = self.font.render(f"时间: {int(self.game_state.get('game_time', 60))}秒", True, WHITE)
            self.screen.blit(time_text, (10, 10))

            # 显示队伍得分 - 使用蛇的长度作为分数
            red_total_length = 0
            blue_total_length = 0

            for player in self.game_state['players'].values():
                if player.get('team') == 'red':
                    red_total_length += len(player.get('snake', []))
                elif player.get('team') == 'blue':
                    blue_total_length += len(player.get('snake', []))

            red_score = self.game_state['red_score']
            blue_score = self.game_state['blue_score']

            red_score_text = self.font.render(
                f"红队分数:{red_score + red_total_length}={red_score}+{red_total_length}", True, RED)
            blue_score_text = self.font.render(
                f"蓝队分数:{blue_score + blue_total_length}={blue_score}+{blue_total_length}", True, BLUE)
            self.screen.blit(red_score_text, (WIDTH - 250, 10))
            self.screen.blit(blue_score_text, (WIDTH - 250, 50))

            # 显示当前玩家信息
            player = self.game_state['players'][self.player_id]
            player_length = len(player.get('snake', []))
            player_info = f"玩家{player['id']} 长度:{player_length} 队伍:{player['team']}"
            info_text = self.font.render(player_info, True, WHITE)
            self.screen.blit(info_text, (10, 50))

            if not player.get('alive', True) and player.get('respawn_timer', 0) > 0:
                respawn_text = self.font.render(f"复活倒计时: {player['respawn_timer']:.1f}", True, WHITE)
                self.screen.blit(respawn_text, (WIDTH // 2 - respawn_text.get_width() // 2, 70))

    def draw_result(self):
        """绘制结果界面"""
        self.screen.fill(BLACK)

        if not self.game_state:
            return

        # 计算队伍总长度
        red_total_length = self.game_state['red_score']
        blue_total_length = self.game_state['blue_score']

        for player in self.game_state['players'].values():
            if player.get('team') == 'red':
                red_total_length += len(player.get('snake', []))
            elif player.get('team') == 'blue':
                blue_total_length += len(player.get('snake', []))

        # 显示结果
        result_text = self.large_font.render("游戏结束!", True, WHITE)
        self.screen.blit(result_text, (WIDTH // 2 - result_text.get_width() // 2, 100))

        red_score_text = self.large_font.render(f"红队总分数: {red_total_length}", True, RED)
        blue_score_text = self.large_font.render(f"蓝队总分数: {blue_total_length}", True, BLUE)
        self.screen.blit(red_score_text, (WIDTH // 2 - red_score_text.get_width() // 2, 200))
        self.screen.blit(blue_score_text, (WIDTH // 2 - blue_score_text.get_width() // 2, 250))

        # 显示胜利队伍
        if red_total_length > blue_total_length:
            winner_text = self.large_font.render("红队胜利!", True, RED)
        elif blue_total_length > red_total_length:
            winner_text = self.large_font.render("蓝队胜利!", True, BLUE)
        else:
            winner_text = self.large_font.render("平局!", True, WHITE)

        self.screen.blit(winner_text, (WIDTH // 2 - winner_text.get_width() // 2, 350))

        # 显示等待下一局
        wait_text = self.font.render("5秒后返回大厅...", True, WHITE)
        self.screen.blit(wait_text, (WIDTH // 2 - wait_text.get_width() // 2, 450))


if __name__ == "__main__":
    client = SnakeGameClient()
