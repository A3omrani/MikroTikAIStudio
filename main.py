import sys, json, html, secrets
from pathlib import Path
from PySide6.QtCore import Qt, QObject, Signal, Slot, QRunnable, QThreadPool
from PySide6.QtGui import QAction, QColor, QPalette
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QLineEdit,QSpinBox,QComboBox,QPushButton,QPlainTextEdit,QLabel,QTabWidget,QFileDialog,QMessageBox,QInputDialog,QColorDialog)
from core import Router, SafeSession, ai_request, validate_plan, VERSION

class Signals(QObject):
    done=Signal(object); error=Signal(str)
class Task(QRunnable):
    def __init__(self,fn): super().__init__(); self.fn=fn; self.signals=Signals()
    def run(self):
        try: self.signals.done.emit(self.fn())
        except Exception as e: self.signals.error.emit(str(e))

class Studio(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle('MikroTik AI Studio '+VERSION+' — Alpha'); self.resize(1100,760)
        self.router=None; self.session=None; self.plan=None; self.steps=[]; self.busy=False; self.accent='#397dce'; self.dark=True; self.pool=QThreadPool(self); self.pool.setMaxThreadCount(1)
        self.tabs=QTabWidget(); self.setCentralWidget(self.tabs)
        view=self.menuBar().addMenu('Appearance')
        for name,dark in [('Dark',True),('Light',False)]:
            action=QAction(name,self); action.triggered.connect(lambda checked=False,d=dark:self.theme(d)); view.addAction(action)
        action=QAction('Accent color…',self); action.triggered.connect(self.pick_color); view.addAction(action)
        self.connection=QWidget(); form=QFormLayout(self.connection); self.host=QLineEdit('192.168.88.1'); self.port=QSpinBox(); self.port.setRange(1,65535); self.port.setValue(22); self.user=QLineEdit('admin'); self.password=QLineEdit(); self.password.setEchoMode(QLineEdit.EchoMode.Password); self.fingerprint=QLineEdit(); self.fingerprint.setPlaceholderText('SHA256:… verified out of band')
        for name,field in [('Router host',self.host),('SSH port',self.port),('Username',self.user),('Password (session only)',self.password),('Pinned SSH host fingerprint',self.fingerprint)]: form.addRow(name,field)
        form.addRow(QLabel('RouterOS 7 • SSH only • verify the host fingerprint independently before connecting.'))
        self.connect_btn=self.button('Connect',self.connect_router); self.disconnect_btn=self.button('Disconnect',self.disconnect); form.addRow(self.connect_btn,self.disconnect_btn); self.tabs.addTab(self.connection,'Connection')
        w,layout=self.page('Configuration'); layout.addWidget(QLabel('Read current settings. Review and remove sensitive information before sending any data to AI.'))
        self.snapshot=QPlainTextEdit(); self.snapshot.setPlaceholderText('Router snapshot or offline pasted configuration…'); layout.addWidget(self.snapshot); layout.addWidget(self.button('Read router snapshot',self.read_snapshot)); layout.addWidget(self.button('Open local configuration',self.open_config))
        w,layout=self.page('AI Assistant'); f=QFormLayout(); self.provider=QComboBox(); self.provider.addItems(['OpenAI','Ollama (local)','OpenRouter','DeepSeek','Custom compatible']); self.base=QLineEdit('https://api.openai.com/v1'); self.model=QLineEdit('gpt-4.1-mini'); self.key=QLineEdit(); self.key.setEchoMode(QLineEdit.EchoMode.Password)
        self.provider.currentTextChanged.connect(self.provider_changed)
        for name,field in [('Provider',self.provider),('Base URL',self.base),('Model',self.model),('API key (session only)',self.key)]: f.addRow(name,field)
        layout.addLayout(f); self.request=QPlainTextEdit(); self.request.setPlaceholderText('Analyze my router security, or request a supported change…'); self.request.setMaximumHeight(110); layout.addWidget(self.request); layout.addWidget(self.button('Analyze / Generate proposal',self.analyze)); self.report=QPlainTextEdit(); self.report.setReadOnly(True); layout.addWidget(self.report); layout.addWidget(self.button('Save report…',self.save_report))
        w,layout=self.page('Changes / Safe Mode'); layout.addWidget(QLabel('Alpha allowlist: DNS cache size and disabling selected unused services. No arbitrary commands.'))
        self.proposal=QPlainTextEdit(); self.proposal.setReadOnly(True); layout.addWidget(self.proposal); self.manual=QLineEdit(); self.manual.setPlaceholderText('Optional manual plan JSON: {"report":"…","changes":[…]}'); layout.addWidget(self.manual); layout.addWidget(self.button('Validate manual plan',self.manual_plan)); self.apply_btn=self.button('Backup + Apply in Safe Mode',self.apply); self.commit_btn=self.button('Commit verified changes',self.commit); self.rollback_btn=self.button('Abort / Rollback',self.rollback); layout.addWidget(self.apply_btn); layout.addWidget(self.commit_btn); layout.addWidget(self.rollback_btn)
        w,layout=self.page('Backup'); layout.addWidget(QLabel('Encrypted binary backup + text export + SHA-256 manifest. Restore manually using RouterOS.'))
        self.backup_btn=self.button('Create and download backup…',self.backup); layout.addWidget(self.backup_btn); self.backup_log=QPlainTextEdit(); self.backup_log.setReadOnly(True); layout.addWidget(self.backup_log)
        w,layout=self.page('History'); self.history=QPlainTextEdit(); self.history.setReadOnly(True); layout.addWidget(self.history); layout.addWidget(self.button('Save history…',lambda:self.save_text(self.history.toPlainText(),'history.txt')))
        self.theme(True); self.refresh(); self.log('Ready. Alpha — use an isolated CHR test router first.')
    def page(self,title):
        w=QWidget(); layout=QVBoxLayout(w); self.tabs.addTab(w,title); return w,layout
    def button(self,text,slot):
        b=QPushButton(text); b.clicked.connect(slot); return b
    def theme(self,dark):
        self.dark=dark; app=QApplication.instance(); app.setStyle('Fusion'); p=QPalette();
        if dark:
            for role,c in [('Window','#161b22'),('WindowText','#e6edf3'),('Base','#0d1117'),('AlternateBase','#21262d'),('Text','#e6edf3'),('Button','#21262d'),('ButtonText','#e6edf3'),('ToolTipBase','#21262d'),('ToolTipText','#e6edf3')]: p.setColor(getattr(QPalette.ColorRole,role),QColor(c))
        p.setColor(QPalette.ColorRole.Highlight,QColor(self.accent)); p.setColor(QPalette.ColorRole.HighlightedText,QColor('#ffffff')); app.setPalette(p)
    def pick_color(self):
        c=QColorDialog.getColor(QColor(self.accent),self)
        if c.isValid(): self.accent=c.name(); self.theme(self.dark)
    def log(self,text):
        from datetime import datetime
        self.history.appendPlainText(datetime.now().isoformat(timespec='seconds')+'  '+text); self.statusBar().showMessage(text)
    def refresh(self):
        self.tabs.setEnabled(not self.busy); connected=self.router is not None; pending=self.session is not None
        
        for field in (self.host,self.port,self.user,self.password,self.fingerprint): field.setEnabled(not connected)
        self.connect_btn.setEnabled(not connected); self.disconnect_btn.setEnabled(connected and not pending); self.apply_btn.setEnabled(connected and bool(self.steps) and not pending); self.backup_btn.setEnabled(connected and not pending); self.commit_btn.setEnabled(pending); self.rollback_btn.setEnabled(pending)
    def task(self,fn,done,fail=None):
        if self.busy:return
        self.busy=True; self.refresh(); self.statusBar().showMessage('Working…'); t=Task(fn)
        self._done=done; self._fail=fail; self._task=t
        t.signals.done.connect(self.task_done,Qt.ConnectionType.QueuedConnection); t.signals.error.connect(self.task_error,Qt.ConnectionType.QueuedConnection); self.pool.start(t)
    @Slot(object)
    def task_done(self,value):
        self.busy=False
        try: self._done(value)
        except Exception as e: self.error(str(e))
        finally: self.refresh()
    @Slot(str)
    def task_error(self,msg):
        self.busy=False
        try:
            if self._fail: self._fail(msg)
            self.error(msg)
        finally: self.refresh()
    def error(self,msg):
        # Avoid displaying/storing secrets in command errors.
        for secret in (self.password.text(),self.key.text()):
            if secret: msg=msg.replace(secret,'[REDACTED]')
        self.log('ERROR: '+msg); QMessageBox.warning(self,'Operation failed',msg)
    def connect_router(self):
        args=(self.host.text().strip(),self.port.value(),self.user.text().strip(),self.password.text(),self.fingerprint.text().strip())
        if not args[0] or not args[2] or not args[4].startswith('SHA256:'): return self.error('Host, username and independently verified SSH fingerprint required')
        self.task(lambda:Router(*args),self.connected)
    def connected(self,r):
        self.router=r; self.password.clear(); self.snapshot.clear(); self.set_plan(None); self.log('SSH connected'); self.tabs.setCurrentIndex(1)
    def disconnect(self):
        if self.session:return
        if self.router:self.router.close(); self.router=None; self.snapshot.clear(); self.set_plan(None); self.log('Disconnected'); self.refresh()
    def read_snapshot(self):
        if not self.router:return self.error('Connect first, or load a local configuration')
        if self.session:return self.error('Finish pending transaction first')
        self.task(self.router.snapshot,lambda s:(self.snapshot.setPlainText(s),self.log('Snapshot captured — review before AI transmission')))
    def open_config(self):
        if self.session:return self.error('Finish pending transaction first')
        name,_=QFileDialog.getOpenFileName(self,'Open configuration','','Text (*.rsc *.txt);;All files (*)')
        if name:
            try:self.snapshot.setPlainText(Path(name).read_text(encoding='utf-8')); self.set_plan(None)
            except Exception as e:self.error(str(e))
    def provider_changed(self,p):
        base,model={'OpenAI':('https://api.openai.com/v1','gpt-4.1-mini'),'Ollama (local)':('http://127.0.0.1:11434/v1','qwen3:4b'),'OpenRouter':('https://openrouter.ai/api/v1',''),'DeepSeek':('https://api.deepseek.com/v1','deepseek-chat'),'Custom compatible':('','')}[p]; self.base.setText(base); self.model.setText(model); self.key.clear()
    def analyze(self):
        if self.session:return self.error('Finish pending transaction first')
        ctx=self.snapshot.toPlainText(); prompt=self.request.toPlainText().strip(); base=self.base.text().strip()
        if not prompt:return self.error('Enter a request')
        if QMessageBox.question(self,'Send reviewed data?',f'The exact text in Configuration and your request will be sent to {base}. Review and remove secrets, IPs and identifying details as needed. Continue?')!=QMessageBox.StandardButton.Yes:return
        args=(base,self.key.text(),self.model.text(),prompt,ctx); self.set_plan(None); self.task(lambda:ai_request(*args),self.ai_done)
    def ai_done(self,p):self.report.setPlainText(p['report']); self.set_plan(p); self.log('AI report received; no configuration applied')
    def set_plan(self,p):
        self.plan=p; self.steps=validate_plan(p)[1] if p else []; self.proposal.setPlainText('\n'.join(c for c,_,_ in self.steps) or 'No executable changes.'); self.refresh()
    def manual_plan(self):
        if self.session:return self.error('Finish pending transaction first')
        try:p,_=validate_plan(self.manual.text()); self.set_plan(p); self.report.setPlainText(p['report']); self.log('Manual structured proposal validated')
        except Exception as e:self.error(str(e))
    def backup_params(self):
        directory=QFileDialog.getExistingDirectory(self,'Select protected backup directory')
        if not directory:return None
        suggested=secrets.token_urlsafe(24); password,ok=QInputDialog.getText(self,'Backup encryption','Save this password securely (required to restore):',QLineEdit.EchoMode.Normal,suggested)
        if not ok:return None
        return directory,password
    def make_backup(self,r,params):
        try:return r.backup(*params)
        except Exception as e:raise RuntimeError('Backup failed: '+str(e).replace(params[1],'[REDACTED]')) from None
    def backup(self):
        params=self.backup_params()
        if params:self.task(lambda:self.make_backup(self.router,params),self.backup_done)
    def backup_done(self,path):self.backup_log.appendPlainText(path); self.log('Backup downloaded: '+path)
    def apply(self):
        if not self.router or not self.steps or self.session:return
        if QMessageBox.question(self,'Approve exact commands','Apply these commands to '+self.host.text()+'?\n\n'+self.proposal.toPlainText()+'\n\nMay affect active services. Test on CHR only.')!=QMessageBox.StandardButton.Yes:return
        params=self.backup_params()
        if not params:return
        r=self.router; steps=list(self.steps)
        def work():
            path=self.make_backup(r,params); s=SafeSession(r)
            try:s.start(); s.apply(steps); return s,path
            except Exception:
                s.rollback(); raise RuntimeError('Apply failed; rollback requested. Verify router independently. Backup: '+path) from None
        def done(result):
            self.session,path=result; self.backup_done(path); self.log('Changes verified in Safe Mode; commit or abort explicitly')
        self.task(work,done)
    def commit(self):
        if not self.session:return
        if QMessageBox.question(self,'Commit','Release Safe Mode and keep the verified changes?')!=QMessageBox.StandardButton.Yes:return
        s=self.session
        def work():
            try:s.commit(self.steps)
            except Exception:s.rollback(); raise
        def done(_):self.session=None; self.set_plan(None); self.log('Safe Mode released; changes committed')
        def fail(_):self.session=None; self.set_plan(None)
        self.task(work,done,fail)
    def rollback(self):
        if not self.session:return
        s=self.session
        def done(_):self.session=None; self.set_plan(None); self.log('Rollback requested; independently verify restoration')
        self.task(s.rollback,done,lambda _:setattr(self,'session',None))
    def save_text(self,txt,default):
        path,_=QFileDialog.getSaveFileName(self,'Save',default,'Text (*.txt);;All files (*)')
        if path:
            try:Path(path).write_text(txt,encoding='utf-8'); self.log('File saved: '+path)
            except Exception as e:self.error(str(e))
    def save_report(self):
        path,selected=QFileDialog.getSaveFileName(self,'Save report','report.html','HTML (*.html);;Text (*.txt);;JSON (*.json)')
        if not path:return
        try:
            suffix=Path(path).suffix.lower(); report=self.report.toPlainText(); proposal=self.proposal.toPlainText()
            if suffix=='.json':data=json.dumps({'report':report,'proposal':self.plan,'status':'Proposal only; see history for execution'},ensure_ascii=False,indent=2)
            elif suffix=='.html':data='<!doctype html><meta charset="utf-8"><title>MikroTik AI Studio report</title><style>body{font:16px system-ui;max-width:900px;margin:40px auto;padding:20px}pre{white-space:pre-wrap;background:#f2f4f8;padding:18px}</style><h1>MikroTik AI Studio — Analysis</h1><p>AI proposal, not proof of execution.</p><pre>'+html.escape(report)+'</pre><h2>Proposed commands</h2><pre>'+html.escape(proposal)+'</pre>'
            else:data=report+'\n\nProposed commands (not proof of execution):\n'+proposal
            Path(path).write_text(data,encoding='utf-8'); self.log('Report saved: '+path)
        except Exception as e:self.error(str(e))
    def closeEvent(self,event):
        if self.busy:event.ignore(); return
        if self.session:
            if QMessageBox.question(self,'Pending Safe Mode','Abort the pending transaction and exit?')!=QMessageBox.StandardButton.Yes:event.ignore(); return
            self.session.rollback()
        if self.router:self.router.close()
        event.accept()

if __name__=='__main__':
    app=QApplication(sys.argv); win=Studio(); win.show(); sys.exit(app.exec())
