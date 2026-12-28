import re
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.clock import Clock
from plyer import tts

# የአንድሮይድ SMS ለማንበብ Pyjnius መጠቀም
try:
    from jnius import autoclass
    PythonActivity = autoclass('org.kivy.android.PythonActivity')
    Uri = autoclass('android.net.Uri')
    ANDROID_AVAILABLE = True
except Exception:
    ANDROID_AVAILABLE = False

class TelebirrTaxiApp(App):
    def build(self):
        self.last_sms_id = None
        self.is_listening = True
        
        self.layout = BoxLayout(orientation='vertical', padding=25, spacing=15)
        
        # ርዕስ
        self.title_label = Label(
            text="Telebirr Taxi Voice Alert", 
            font_size='24sp', 
            bold=True,
            color=(0.2, 0.8, 1, 1),
            size_hint=(1, 0.1)
        )
        
        # የሁኔታ መግለጫ (Status)
        self.status_label = Label(
            text="Status: Auto-Listening for 127 SMS...",
            font_size='16sp',
            color=(0.2, 1, 0.2, 1),
            size_hint=(1, 0.08)
        )
        
        # መቆጣጠሪያ ቁልፍ (ማቆሚያ / ማስጀመሪያ)
        self.toggle_btn = Button(
            text="PAUSE LISTENING",
            font_size='18sp',
            bold=True,
            background_color=(0.8, 0.2, 0.2, 1),
            size_hint=(1, 0.1)
        )
        self.toggle_btn.bind(on_press=self.toggle_listening)
        
        # የመጨረሻውን ገቢ በትልቁ የሚያሳይ
        self.latest_box = Label(
            text="Waiting for passenger payment...",
            font_size='20sp',
            bold=True,
            halign='center',
            size_hint=(1, 0.22)
        )
        
        # የቀን ዝርዝር (History) ርዕስ
        self.hist_title = Label(
            text="--- Today's Telebirr Transfers ---",
            font_size='16sp',
            color=(0.8, 0.8, 0.8, 1),
            size_hint=(1, 0.07)
        )
        
        # የገቢ ዝርዝር መያዣ (Scrollable History)
        self.scroll = ScrollView(size_hint=(1, 0.43))
        self.history_label = Label(
            text="No transfers recorded yet.\n",
            font_size='16sp',
            size_hint_y=None,
            halign='left',
            valign='top'
        )
        self.history_label.bind(texture_size=self.history_label.setter('size'))
        self.scroll.add_widget(self.history_label)
        
        self.layout.add_widget(self.title_label)
        self.layout.add_widget(self.status_label)
        self.layout.add_widget(self.toggle_btn)
        self.layout.add_widget(self.latest_box)
        self.layout.add_widget(self.hist_title)
        self.layout.add_widget(self.scroll)
        
        # አፑ ሲከፈት የድሮ SMS እንዳያነብ የመጨረሻውን ID መያዝ
        if ANDROID_AVAILABLE:
            self.init_last_sms()
            # በየ 2 ሰከንዱ አዲስ SMS መኖሩን ማረጋገጥ
            Clock.schedule_interval(self.check_new_sms, 2.0)
        else:
            self.status_label.text = "Error: Pyjnius not installed or SMS denied"
            self.status_label.color = (1, 0.2, 0.2, 1)
            
        return self.layout

    def toggle_listening(self, instance):
        self.is_listening = not self.is_listening
        if self.is_listening:
            self.toggle_btn.text = "PAUSE LISTENING"
            self.toggle_btn.background_color = (0.8, 0.2, 0.2, 1)
            self.status_label.text = "Status: Auto-Listening for 127 SMS..."
            self.status_label.color = (0.2, 1, 0.2, 1)
        else:
            self.toggle_btn.text = "START LISTENING"
            self.toggle_btn.background_color = (0.1, 0.7, 0.2, 1)
            self.status_label.text = "Status: Paused"
            self.status_label.color = (1, 0.8, 0.2, 1)

    def get_latest_sms(self):
        try:
            activity = PythonActivity.mActivity
            content_resolver = activity.getContentResolver()
            uri = Uri.parse("content://sms/inbox")
            cursor = content_resolver.query(uri, ["_id", "address", "body"], None, None, "_id DESC")
            if cursor and cursor.moveToFirst():
                sms_id = cursor.getString(0)
                sender_num = cursor.getString(1)
                body = cursor.getString(2)
                cursor.close()
                return sms_id, sender_num, body
            if cursor:
                cursor.close()
        except Exception as e:
            self.status_label.text = f"Permission Error: {str(e)[:30]}"
            self.status_label.color = (1, 0.2, 0.2, 1)
        return None, None, None

    def init_last_sms(self):
        sms_id, _, _ = self.get_latest_sms()
        if sms_id:
            self.last_sms_id = sms_id

    def check_new_sms(self, dt):
        if not self.is_listening:
            return
            
        sms_id, sender_num, body = self.get_latest_sms()
        
        # አዲስ SMS ከመጣ ብቻ
        if sms_id and sms_id != self.last_sms_id:
            self.last_sms_id = sms_id
            # መልእክቱ ከ 127 (Telebirr) የመጣ መሆኑን ማረጋገጥ
            if sender_num and "127" in sender_num:
                self.process_telebirr_sms(body)

    # የኢትዮጵያ ስሞችን አነባበብ (Pronunciation) ማስተካከያ
    def fix_pronunciation(self, name):
        words = name.split()
        fixed_words = []
        for w in words:
            lower_w = w.lower()
            if lower_w.endswith("ye"):
                w = w[:-2] + "-yay"
            elif lower_w.endswith("ew"):
                w = w[:-2] + "-oh"
            elif lower_w.endswith("e") and len(w) > 2:
                w = w[:-1] + "eh"
            fixed_words.append(w)
        return ", ".join(fixed_words)

    def process_telebirr_sms(self, sms_text):
        amount = None
        sender = None
        
        # 1. ከሌላ ሰው ቴሌብር ሲላክ
        if "ተቀብለዋል" in sms_text and "ብር" in sms_text:
            pattern_p2p = r"ከ\s*(.*?)\s*\(\d+\*+\d+\)\s*([\d,]+\.\d{2})\s*ብር"
            match = re.search(pattern_p2p, sms_text, re.DOTALL)
            if match:
                sender = match.group(1).strip().replace("\n", " ")
                amount = match.group(2).replace(",", "")

        # 2. ከባንክ ወደ ቴሌብር ሲላክ
        elif "ተላልፏል" in sms_text and "ብር ከ" in sms_text:
            pattern_bank = r"([\d,]+\.\d{2})\s*ብር\s*ከ\s*(.*?)\s*ወደ"
            match = re.search(pattern_bank, sms_text, re.DOTALL)
            if match:
                amount = match.group(1).replace(",", "")
                sender = match.group(2).strip().replace("\n", " ")

        if amount and sender:
            clean_amount = amount[:-3] if amount.endswith(".00") else amount
            
            # ስክሪኑ ላይ ማሳየት
            self.latest_box.text = f"RECEIVED: {clean_amount} Birr\nFrom: {sender}"
            self.latest_box.color = (0.2, 1, 0.2, 1)
            
            # ታሪክ (History) ላይ መጨመር
            if "No transfers" in self.history_label.text:
                self.history_label.text = ""
            self.history_label.text = f"• {clean_amount} Birr - {sender}\n" + self.history_label.text
            
            # ድምጽ ማውጣት
            spoken_sender = self.fix_pronunciation(sender) if "Bank" not in sender else sender
            voice_message = f"{clean_amount} Birr, received from, {spoken_sender}"
            try:
                tts.speak(voice_message)
            except Exception:
                pass

if __name__ == '__main__':
    TelebirrTaxiApp().run()
