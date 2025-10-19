import tkinter as tk
from tkinter import ttk
import threading


class ServerUI:
    def __init__(self, server):
        self.server = server
        self.root = tk.Tk()
        self.root.title("服务器控制台")
        self.root.geometry("450x300")

        self.server_thread = None
        self.create_elements()

    def create_elements(self):
        # 选择玩家人数
        self.label_num_player = tk.Label(self.root, text="玩家人数：", anchor='w')
        self.label_num_player.place(x=10, y=10, width=60, height=30)
        self.combo_box_num_pleyer = tk.ttk.Combobox(self.root, values=[2, 4, 6, 8])
        self.combo_box_num_pleyer.current(0)
        self.combo_box_num_pleyer.place(x=70, y=15, width=35, height=20)

        # 输入游戏时长
        self.label_game_time = tk.Label(self.root, text="游戏时长：", anchor='w')
        self.label_game_time.place(x=10, y=40, width=60, height=30)
        self.entry_game_time = tk.Entry(self.root)
        self.entry_game_time.insert(0, "60")
        self.entry_game_time.place(x=70, y=45, width=35, height=20)

        # 输入食物数量
        self.label_initial_food = tk.Label(self.root, text="食物数量：", anchor='w')
        self.label_initial_food.place(x=10, y=70, width=60, height=30)
        self.entry_initial_food = tk.Entry(self.root)
        self.entry_initial_food.insert(0, "15")
        self.entry_initial_food.place(x=70, y=75, width=35, height=20)

        # 输入复活时间
        self.label_respawn_time = tk.Label(self.root, text="复活时间：", anchor='w')
        self.label_respawn_time.place(x=10, y=100, width=60, height=30)
        self.entry_respawn_time = tk.Entry(self.root)
        self.entry_respawn_time.insert(0, "5")
        self.entry_respawn_time.place(x=70, y=105, width=35, height=20)

        # 选择地图类型
        self.label_border_type = tk.Label(self.root, text="边界类型：", anchor='w')
        self.label_border_type.place(x=10, y=130, width=60, height=30)
        self.combo_box_border_type = tk.ttk.Combobox(self.root, values=['finite', 'infinite'])
        self.combo_box_border_type.current(0)
        self.combo_box_border_type.place(x=70, y=135, width=80, height=20)

        # 输入游戏速度
        self.label_tick_rate = tk.Label(self.root, text="游戏速度：", anchor='w')
        self.label_tick_rate.place(x=110, y=10, width=80, height=30)
        self.entry_tick_rate = tk.Entry(self.root)
        self.entry_tick_rate.insert(0, "0.1")
        self.entry_tick_rate.place(x=170, y=15, width=35, height=20)

        # 输入特殊食物概率
        self.label_special_food = tk.Label(self.root, text="特殊概率：", anchor='w')
        self.label_special_food.place(x=110, y=40, width=80, height=30)
        self.entry_special_food_prob = tk.Entry(self.root)
        self.entry_special_food_prob.insert(0, "0.1")
        self.entry_special_food_prob.place(x=170, y=45, width=35, height=20)

        # 输入特殊食物时长
        self.label_special_food_duration = tk.Label(self.root, text="特殊时长：", anchor='w')
        self.label_special_food_duration.place(x=110, y=70, width=80, height=30)
        self.entry_special_food_duration = tk.Entry(self.root)
        self.entry_special_food_duration.insert(0, "10")
        self.entry_special_food_duration.place(x=170, y=75, width=35, height=20)

        # 输入连接类型
        self.label_connection_type = tk.Label(self.root, text="连接类型：", anchor='w')
        self.label_connection_type.place(x=110, y=100, width=80, height=30)
        self.combo_box_connection_type = tk.ttk.Combobox(self.root, values=['ipv4', 'ipv6'])
        self.combo_box_connection_type.current(0)
        self.combo_box_connection_type.place(x=170, y=105, width=50, height=20)

        # 日志提示框
        self.text_log = tk.Text(self.root, wrap='word')
        self.text_log.place(x=220, y=10, width=220, height=280)

        # 开始按钮
        self.button_start = tk.Button(self.root, text="开启服务器", command=self.start_server)
        self.button_start.place(x=10, y=240, width=80, height=30)

        # 停止按钮
        self.button_stop = tk.Button(self.root, text="中止", command=self.stop_server, state='disabled')
        self.button_stop.place(x=100, y=240, width=50, height=30)

        # 版本信息
        self.label_version = tk.Label(self.root, text=f"版本：{self.server.version}", anchor='w')
        self.label_version.place(x=10, y=270, width=100, height=30)

    def start_server(self):
        # 获取用户输入的设置
        num_player = int(self.combo_box_num_pleyer.get())
        game_time = int(self.entry_game_time.get())
        initial_food = int(self.entry_initial_food.get())
        respawn_time = float(self.entry_respawn_time.get())
        border_type = self.combo_box_border_type.get()
        tick_rate = float(self.entry_tick_rate.get())
        special_food_prob = float(self.entry_special_food_prob.get())
        special_food_duration = float(self.entry_special_food_duration.get())
        ip_type = self.combo_box_connection_type.get()

        # 更新服务器设置
        self.server.game_setting['num_player'] = num_player
        self.server.game_setting['game_time'] = game_time
        self.server.game_setting['initial_food'] = initial_food
        self.server.game_setting['respawn_time'] = respawn_time
        self.server.game_setting['border_type'] = border_type
        self.server.game_setting['tick_rate'] = tick_rate
        self.server.game_setting['special_food_prob'] = special_food_prob
        self.server.game_setting['special_food_duration'] = special_food_duration
        self.server.game_setting['ip_type'] = ip_type

        # 禁用输入框和按钮
        self.combo_box_num_pleyer.config(state='disabled')
        self.entry_game_time.config(state='disabled')
        self.entry_initial_food.config(state='disabled')
        self.entry_respawn_time.config(state='disabled')
        self.combo_box_border_type.config(state='disabled')
        self.entry_tick_rate.config(state='disabled')
        self.button_start.config(state='disabled')
        self.entry_special_food_prob.config(state='disabled')
        self.entry_special_food_duration.config(state='disabled')
        self.combo_box_connection_type.config(state='disabled')
        self.button_stop.config(state='normal')

        # 启动服务器
        self.server_thread = threading.Thread(target=self.server.start)
        self.server_thread.daemon = True
        self.server_thread.start()

    def stop_server(self):
        # 停止服务器
        self.server.stop_server()

        # 启用输入框和按钮
        self.combo_box_num_pleyer.config(state='normal')
        self.entry_game_time.config(state='normal')
        self.entry_initial_food.config(state='normal')
        self.entry_respawn_time.config(state='normal')
        self.combo_box_border_type.config(state='normal')
        self.entry_tick_rate.config(state='normal')
        self.button_start.config(state='normal')
        self.entry_special_food_prob.config(state='normal')
        self.entry_special_food_duration.config(state='normal')
        self.combo_box_connection_type.config(state='normal')
        self.button_stop.config(state='disabled')

    def print_info(self, info):
        self.text_log.insert(tk.END, info)
        self.text_log.see(tk.END)

