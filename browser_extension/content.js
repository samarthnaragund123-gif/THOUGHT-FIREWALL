// content.js - Universal AI Thought Firewall Content Script for ANY live website

const BACKEND_URL = 'http://localhost:8000/api/analyze';
const DASHBOARD_URL = 'http://localhost:5173/analysis';

// ── 1. FLOATING HIGHLIGHT SCANNER (WORKS ON ANY WEBPAGE) ──────────────────────
let floatingButton = null;
let currentSelectionText = '';

function createFloatingButton() {
    if (floatingButton) return floatingButton;
    
    floatingButton = document.createElement('div');
    floatingButton.id = 'ai-firewall-highlight-btn';
    floatingButton.innerHTML = `
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path>
        </svg>
        <span>Analyze Threat</span>
    `;
    document.body.appendChild(floatingButton);

    floatingButton.addEventListener('mousedown', (e) => {
        e.preventDefault();
        e.stopPropagation();
        if (currentSelectionText) {
            hideFloatingButton();
            triggerAnalysis(currentSelectionText, e.pageX, e.pageY);
        }
    });

    return floatingButton;
}

function showFloatingButton(x, y) {
    const btn = createFloatingButton();
    btn.style.left = `${Math.max(10, x - 50)}px`;
    btn.style.top = `${Math.max(10, y - 45)}px`;
    btn.style.display = 'flex';
}

function hideFloatingButton() {
    if (floatingButton) {
        floatingButton.style.display = 'none';
    }
}

// Listen for text selection across any live webpage
document.addEventListener('mouseup', (e) => {
    // If clicking on our own extension popup, don't clear
    if (e.target.closest('#ai-firewall-modal') || e.target.closest('#ai-firewall-highlight-btn') || e.target.closest('#ai-firewall-fab')) {
        return;
    }

    setTimeout(() => {
        const selection = window.getSelection();
        const text = selection ? selection.toString().trim() : '';

        if (text && text.length >= 8) {
            currentSelectionText = text;
            const range = selection.getRangeAt(0);
            const rect = range.getBoundingClientRect();
            // Position above the center of selected text
            const x = rect.left + window.scrollX + (rect.width / 2);
            const y = rect.top + window.scrollY;
            showFloatingButton(x, y);
        } else {
            hideFloatingButton();
        }
    }, 10);
});

document.addEventListener('mousedown', (e) => {
    if (!e.target.closest('#ai-firewall-highlight-btn') && !e.target.closest('#ai-firewall-modal')) {
        hideFloatingButton();
    }
});

// ── 2. MODAL RESULT OVERLAY (WORKS ON ANY WEBPAGE) ────────────────────────────
function showAnalysisModal(data, posX, posY, originalText) {
    let modal = document.getElementById('ai-firewall-modal');
    if (modal) modal.remove();

    modal = document.createElement('div');
    modal.id = 'ai-firewall-modal';

    const isHighRisk = data.overallScore >= 60;
    const isMedRisk = data.overallScore >= 25 && data.overallScore < 60;
    const severityColor = isHighRisk ? '#ff003c' : isMedRisk ? '#ff9900' : '#00ffa2';
    const severityLabel = isHighRisk ? 'CRITICAL THREAT' : isMedRisk ? 'SUSPICIOUS CONTENT' : 'SAFE CONTENT';

    let flagsHtml = '';
    if (data.flags && data.flags.length > 0) {
        flagsHtml = data.flags.map(f => `
            <div class="aifw-flag-item">
                <span class="aifw-flag-title">⚠️ ${escapeHtml(f.type)} (${f.amount.toFixed(0)}%)</span>
                <span class="aifw-flag-desc">${escapeHtml(f.details || '')}</span>
            </div>
        `).join('');
    } else {
        flagsHtml = `<div class="aifw-flag-item aifw-flag-safe">✅ No deceptive manipulation, phishing, or scam patterns detected.</div>`;
    }

    modal.innerHTML = `
        <div class="aifw-modal-header" style="border-bottom: 1px solid ${severityColor}40;">
            <div class="aifw-header-left">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="${severityColor}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path>
                </svg>
                <span class="aifw-title">AI THOUGHT FIREWALL</span>
            </div>
            <button class="aifw-close-btn" id="aifw-modal-close">✕</button>
        </div>

        <div class="aifw-verdict-box" style="background: ${severityColor}15; border: 1px solid ${severityColor}50;">
            <div>
                <div class="aifw-verdict-status" style="color: ${severityColor};">${severityLabel}</div>
                <div class="aifw-verdict-sub">Neural scan via PyTorch BiLSTM</div>
            </div>
            <div class="aifw-score-pill" style="background: ${severityColor}; color: #05050a;">
                ${data.overallScore.toFixed(0)}/100
            </div>
        </div>

        <div class="aifw-summary-box">
            <div class="aifw-label">SUMMARY</div>
            <p class="aifw-summary-text">${escapeHtml(data.aiSummary || "Analysis completed.")}</p>
        </div>

        <div class="aifw-flags-section">
            <div class="aifw-label">DETECTED PATTERNS</div>
            ${flagsHtml}
        </div>

        <div class="aifw-footer">
            <button class="aifw-deep-btn" id="aifw-open-dashboard">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"></line><line x1="12" y1="20" x2="12" y2="4"></line><line x1="6" y1="20" x2="6" y2="14"></line></svg>
                View Full SOC Telemetry
            </button>
        </div>
    `;

    document.body.appendChild(modal);

    // Position modal near cursor, ensuring it stays on-screen
    const modalWidth = 360;
    let left = posX - (modalWidth / 2);
    if (left < 20) left = 20;
    if (left + modalWidth > window.innerWidth - 20) left = window.innerWidth - modalWidth - 20;

    let top = posY + 20;
    if (top + 400 > window.innerHeight + window.scrollY) {
        top = Math.max(20, posY - 420);
    }

    modal.style.left = `${left}px`;
    modal.style.top = `${top}px`;

    // Hook events
    document.getElementById('aifw-modal-close').onclick = () => modal.remove();
    document.getElementById('aifw-open-dashboard').onclick = () => {
        window.open(`${DASHBOARD_URL}?reportId=${data.reportId}`, '_blank');
    };
}

function showScanningToast(posX, posY) {
    let toast = document.getElementById('aifw-scanning-toast');
    if (!toast) {
        toast = document.createElement('div');
        toast.id = 'aifw-scanning-toast';
        document.body.appendChild(toast);
    }
    toast.innerHTML = `
        <div class="aifw-spinner"></div>
        <span>Evaluating with AI Firewall...</span>
    `;
    toast.style.left = `${Math.max(20, posX - 90)}px`;
    toast.style.top = `${Math.max(20, posY - 45)}px`;
    toast.style.display = 'flex';
    return toast;
}

function hideScanningToast() {
    const toast = document.getElementById('aifw-scanning-toast');
    if (toast) toast.style.display = 'none';
}

async function triggerAnalysis(text, posX, posY) {
    const toast = showScanningToast(posX, posY);
    try {
        const res = await fetch(BACKEND_URL, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text })
        });

        if (!res.ok) {
            throw new Error(`Server returned status ${res.status}`);
        }

        const data = await res.json();
        hideScanningToast();
        showAnalysisModal(data, posX, posY, text);
    } catch (err) {
        hideScanningToast();
        alert(`AI Thought Firewall: Could not contact backend at ${BACKEND_URL}.\nPlease make sure 'python main.py' is running in your backend folder!`);
    }
}

// ── 3. FLOATING BADGE IN BOTTOM-RIGHT (QUICK ACTION) ──────────────────────────
function createFloatingBadge() {
    if (document.getElementById('ai-firewall-fab')) return;

    const fab = document.createElement('div');
    fab.id = 'ai-firewall-fab';
    fab.title = "AI Thought Firewall is active on this page. Highlight any text or click here to scan!";
    fab.innerHTML = `
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#00ffa2" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path>
        </svg>
        <span>AI Firewall Active</span>
    `;

    fab.onclick = () => {
        const selection = window.getSelection().toString().trim();
        if (selection && selection.length >= 8) {
            triggerAnalysis(selection, window.innerWidth - 380, window.innerHeight / 2);
        } else {
            const promptText = prompt("🛡️ AI Thought Firewall - Quick Threat Scan:\n\nPaste any suspicious text, ad, or message to scan for scams, phishing, and manipulation:");
            if (promptText && promptText.trim().length >= 8) {
                triggerAnalysis(promptText.trim(), window.innerWidth / 2, window.innerHeight / 2 + window.scrollY);
            }
        }
    };

    document.body.appendChild(fab);
}

// ── 4. BACKWARD COMPATIBILITY: LOCAL DUMMY SITE (.card) INLINE BUTTONS ────────
function injectLocalCardButtons() {
    const posts = document.querySelectorAll('.card');
    posts.forEach(post => {
        if (post.querySelector('.ext-analyze-btn')) return;
        const contentDiv = post.querySelector('.post-content');
        if (!contentDiv) return;

        const textContent = contentDiv.textContent.trim();
        const btnContainer = document.createElement('div');
        btnContainer.className = 'ext-btn-container';

        const analyzeBtn = document.createElement('button');
        analyzeBtn.className = 'ext-analyze-btn';
        analyzeBtn.innerHTML = `🛡️ Analyze Threat`;

        analyzeBtn.onclick = async () => {
            analyzeBtn.innerHTML = `Evaluating...`;
            analyzeBtn.disabled = true;
            try {
                const res = await fetch(BACKEND_URL, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ text: textContent })
                });
                const data = await res.json();
                renderInlineOverlay(post, data);
            } catch (err) {
                alert("Extension failed to contact backend. Is port 8000 running?");
            }
            analyzeBtn.innerHTML = `✓ Analysis Complete`;
        };

        btnContainer.appendChild(analyzeBtn);
        contentDiv.parentNode.insertBefore(btnContainer, contentDiv.nextSibling);
    });
}

function renderInlineOverlay(postNode, data) {
    const existing = postNode.querySelector('.ext-overlay');
    if (existing) existing.remove();

    const overlay = document.createElement('div');
    overlay.className = 'ext-overlay';

    const isHighRisk = data.overallScore >= 60;
    const isMedRisk = data.overallScore >= 25 && data.overallScore < 60;
    const severityColor = isHighRisk ? '#ff003c' : isMedRisk ? '#ff9900' : '#00ffa2';

    let flagsHtml = '';
    if (data.flags && data.flags.length > 0) {
        flagsHtml = data.flags.map(f => `
            <div class="ext-flag">
                <strong>⚠️ ${escapeHtml(f.type)} (${f.amount.toFixed(1)}%)</strong>
                <p>${escapeHtml(f.details || '')}</p>
            </div>
        `).join('');
    } else {
        flagsHtml = '<div class="ext-flag safe">✅ Content appears completely safe.</div>';
    }

    overlay.innerHTML = `
        <div class="ext-overlay-header">
            <h3>Firewall Threat Analysis</h3>
            <span class="ext-score" style="background-color: ${severityColor};">Risk: ${data.overallScore.toFixed(1)} / 100</span>
        </div>
        <div class="ext-summary">
            <strong>AI Summary:</strong>
            <p>${escapeHtml(data.aiSummary || "No summary generated.")}</p>
        </div>
        <div class="ext-flags-container">
            <h4>Detailed Flags</h4>
            ${flagsHtml}
        </div>
        ${data.reportId ? `
            <div style="margin-top: 15px; display: flex; justify-content: flex-end;">
                <button onclick="window.open('${DASHBOARD_URL}?reportId=${data.reportId}', '_blank')" class="ext-analyze-btn" style="background: linear-gradient(135deg, #10b981, #059669);">
                    View Full SOC Report
                </button>
            </div>
        ` : ''}
    `;
    postNode.appendChild(overlay);
}

function escapeHtml(str) {
    if (!str) return '';
    return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

// ── 5. INITIALIZATION ────────────────────────────────────────────────────────
function init() {
    createFloatingBadge();
    injectLocalCardButtons();

    // Auto-detect dynamic content (SPAs)
    const observer = new MutationObserver(() => {
        injectLocalCardButtons();
    });
    if (document.body) {
        observer.observe(document.body, { childList: true, subtree: true });
    }
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
} else {
    init();
}
