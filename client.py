import threading
import socket
import argparse
import os
import sys
import tkinter as tk
from queue import Queue, Empty

class Send(threading.Thread):
    def __init__(self, sock, name, message_queue):
        super().__init__()
        self.sock = sock
        self.name = name
        self.message_queue = message_queue

    def run(self):
        while True:
            try:
                message = self.message_queue.get(block=True)
                if message == "QUIT":
                    self.sock.sendall(f'Server: {self.name} has left the chat.'.encode('utf-8'))
                    break
                else:
                    self.sock.sendall(f'{self.name}: {message}'.encode('utf-8'))
            except Exception as e:
                print(f'Error sending message: {e}')
                break
        print('\nQuitting...')
        self.sock.close()

class Receive(threading.Thread):
    def __init__(self, sock, name, message_listbox):
        super().__init__()
        self.sock = sock
        self.name = name
        self.message_listbox = message_listbox

    def run(self):
        while True:
            try:
                message = self.sock.recv(1024).decode('utf-8')
                if message:
                    # Update GUI from main thread using after
                    self.message_listbox.after(0, lambda: self.message_listbox.insert(tk.END, message))
                else:
                    self.message_listbox.after(0, lambda: self.message_listbox.insert(tk.END, 'No. We have lost connection to the server'))
                    break
            except Exception as e:
                self.message_listbox.after(0, lambda: self.message_listbox.insert(tk.END, f'Error: {e}'))
                break
        print('\nQuitting...')
        self.sock.close()

class Client:
    def __init__(self, host, port):
        self.host = host
        self.port = port
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.name = None
        self.messages = None
        self.message_queue = Queue()

    def start(self):
        try:
            self.sock.connect((self.host, self.port))
            print(f'Successfully connected to {self.host}:{self.port}')
        except ConnectionRefusedError:
            print(f'Error: Could not connect to server at {self.host}:{self.port}')
            sys.exit(1)

        self.name = input('Your name: ')
        print(f'Welcome, {self.name}! Getting ready to send and receive messages...')

        send = Send(self.sock, self.name, self.message_queue)
        receive = Receive(self.sock, self.name, self.messages)
        send.start()
        receive.start()

        self.sock.sendall(f'Server: {self.name} has joined the chat. Say whatshupp'.encode('utf-8'))
        print("\rReady! Leave the chatroom anytime by typing 'QUIT'\n")
        return receive

    def send(self, text_input):
        message = text_input.get().strip()
        text_input.delete(0, tk.END)
        if message:
            self.messages.insert(tk.END, f'{self.name}: {message}')
            self.message_queue.put(message)
            if message == "QUIT":
                self.sock.close()
                self.messages.winfo_toplevel().destroy()
                sys.exit(0)

def main(host, port):
    client = Client(host, port)
    receive = client.start()

    window = tk.Tk()
    window.title("Chatroom")

    # Message display
    from_message = tk.Frame(master=window)
    scroll_bar = tk.Scrollbar(master=from_message)
    messages = tk.Listbox(master=from_message, yscrollcommand=scroll_bar.set)
    scroll_bar.config(command=messages.yview)
    scroll_bar.pack(side=tk.LEFT, fill=tk.Y)
    messages.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
    client.messages = messages
    receive.message_listbox = messages

    from_message.grid(row=0, column=0, columnspan=2, sticky="nsew")

    # Message input
    from_entry = tk.Frame(master=window)
    text_input = tk.Entry(master=from_entry)
    text_input.pack(fill=tk.BOTH, expand=True)
    text_input.bind("<Return>", lambda x: client.send(text_input))
    text_input.insert(0, "Write your message here")
    text_input.bind("<FocusIn>", lambda x: text_input.delete(0, tk.END) if text_input.get() == "Write your message here" else None)

    from_entry.grid(row=1, column=0, padx=10, sticky="ew")

    # Send button
    btn_send = tk.Button(master=window, text='Send', command=lambda: client.send(text_input))
    btn_send.grid(row=1, column=1, pady=10, sticky="ew")

    window.rowconfigure(0, minsize=500, weight=1)
    window.rowconfigure(1, minsize=50, weight=0)
    window.columnconfigure(0, minsize=500, weight=1)
    window.columnconfigure(1, minsize=200, weight=0)

    window.mainloop()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Chatroom Client")
    parser.add_argument('host', help='Interface the server listens at')
    parser.add_argument('-p', metavar='PORT', type=int, default=1060, help='TCP port (default 1060)')
    args = parser.parse_args()
    main(args.host, args.p)