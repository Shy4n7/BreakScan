"""
app.py — BreakScan Streamlit Application

AI-powered code impact analysis tool that predicts what breaks when you change code.
"""

import streamlit as st
import re
import os
from datetime import datetime
from context_gatherer import gather_context


def parse_impact_report(response: str) -> dict:
    """
    Parse Bob's impact report response into structured data.
    
    Args:
        response: Raw markdown response from Bob
        
    Returns:
        Dict with keys: direct_breaks, indirect_breaks, safe, summary
    """
    result = {
        "direct_breaks": [],
        "indirect_breaks": [],
        "safe": [],
        "summary": ""
    }
    
    # Extract summary first
    summary_match = re.search(r'SUMMARY:\s*(.+?)(?:\n|$)', response, re.IGNORECASE)
    if summary_match:
        result["summary"] = summary_match.group(1).strip()
    
    # Split response into sections by emoji headers
    sections = {
        "direct": re.search(r'🔴\s*DIRECT BREAKS.*?:\s*\n(.*?)(?=🟡|🟢|$)', response, re.DOTALL | re.IGNORECASE),
        "indirect": re.search(r'🟡\s*INDIRECT BREAKS.*?:\s*\n(.*?)(?=🔴|🟢|$)', response, re.DOTALL | re.IGNORECASE),
        "safe": re.search(r'🟢\s*SAFE.*?:\s*\n(.*?)(?=🔴|🟡|SUMMARY|$)', response, re.DOTALL | re.IGNORECASE)
    }
    
    # Parse each section
    for section_name, match in sections.items():
        if not match:
            continue
            
        section_text = match.group(1).strip()
        lines = section_text.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line or not line.startswith('-'):
                continue
            
            # Remove leading "- "
            line = line[1:].strip()
            
            # Parse pattern: <file>:<location> — <reason> or <file> — <reason>
            if ' — ' in line or ' - ' in line:
                separator = ' — ' if ' — ' in line else ' - '
                parts = line.split(separator, 1)
                file_location = parts[0].strip()
                reason = parts[1].strip() if len(parts) > 1 else ""
                
                # Split file and location
                if ':' in file_location:
                    file_parts = file_location.split(':', 1)
                    file = file_parts[0].strip()
                    location = file_parts[1].strip()
                else:
                    file = file_location
                    location = ""
                
                item = {
                    "file": file,
                    "location": location,
                    "reason": reason
                }
                
                # Edge case: Move SAFE items with "but" to INDIRECT
                if section_name == "safe" and ("but will be incompatible" in reason.lower() or 
                                               (reason.lower().startswith("but ") or " but " in reason.lower())):
                    result["indirect_breaks"].append(item)
                else:
                    if section_name == "direct":
                        result["direct_breaks"].append(item)
                    elif section_name == "indirect":
                        result["indirect_breaks"].append(item)
                    elif section_name == "safe":
                        result["safe"].append(item)
    
    return result


def render_impact_cards(parsed_report: dict):
    """Render color-coded impact cards from parsed report."""
    
    # Summary banner
    if parsed_report["summary"]:
        st.info(f"📊 **Summary**: {parsed_report['summary']}")
    
    # Direct breaks (red)
    if parsed_report["direct_breaks"]:
        st.error("🔴 **DIRECT BREAKS** (will crash immediately)")
        for item in parsed_report["direct_breaks"]:
            with st.container():
                location_str = f":{item['location']}" if item['location'] else ""
                st.markdown(f"**`{item['file']}{location_str}`**")
                st.markdown(f"↳ {item['reason']}")
                st.divider()
    
    # Indirect breaks (yellow)
    if parsed_report["indirect_breaks"]:
        st.warning("🟡 **INDIRECT BREAKS** (behavioral issues, wrong output)")
        for item in parsed_report["indirect_breaks"]:
            with st.container():
                location_str = f":{item['location']}" if item['location'] else ""
                st.markdown(f"**`{item['file']}{location_str}`**")
                st.markdown(f"↳ {item['reason']}")
                st.divider()
    
    # Safe components (green)
    if parsed_report["safe"]:
        st.success("🟢 **SAFE** (confirmed no dependency)")
        for item in parsed_report["safe"]:
            with st.container():
                st.markdown(f"**`{item['file']}`**")
                st.markdown(f"↳ {item['reason']}")
                st.divider()


def export_report_markdown(parsed_report: dict, change_description: str, target_file: str) -> str:
    """Generate markdown export of the impact report."""
    lines = []
    lines.append("# BreakScan Impact Analysis Report")
    lines.append(f"\n**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"\n**Target File**: {target_file if target_file else 'Not specified'}")
    lines.append(f"\n**Change Description**:\n{change_description}")
    lines.append("\n---\n")
    
    # Summary
    if parsed_report["summary"]:
        lines.append(f"## Summary\n\n{parsed_report['summary']}\n")
    
    # Direct breaks
    if parsed_report["direct_breaks"]:
        lines.append("## 🔴 Direct Breaks (will crash immediately)\n")
        for item in parsed_report["direct_breaks"]:
            location_str = f":{item['location']}" if item['location'] else ""
            lines.append(f"- **{item['file']}{location_str}**")
            lines.append(f"  - {item['reason']}\n")
    
    # Indirect breaks
    if parsed_report["indirect_breaks"]:
        lines.append("## 🟡 Indirect Breaks (behavioral issues)\n")
        for item in parsed_report["indirect_breaks"]:
            location_str = f":{item['location']}" if item['location'] else ""
            lines.append(f"- **{item['file']}{location_str}**")
            lines.append(f"  - {item['reason']}\n")
    
    # Safe
    if parsed_report["safe"]:
        lines.append("## 🟢 Safe (no dependency)\n")
        for item in parsed_report["safe"]:
            lines.append(f"- **{item['file']}**")
            lines.append(f"  - {item['reason']}\n")
    
    return "\n".join(lines)


def main():
    """Main Streamlit application."""
    
    # Page config
    st.set_page_config(
        page_title="BreakScan - Impact Analysis",
        page_icon="🔍",
        layout="wide"
    )
    
    # Custom CSS
    st.markdown("""
    <style>
    .stTextArea textarea {
        font-family: 'Courier New', monospace;
        font-size: 12px;
    }
    .stCodeBlock {
        font-size: 12px;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Header
    st.title("🔍 BreakScan — AI-Powered Impact Analysis")
    st.markdown("Predict what breaks when you change code, powered by AI analysis")
    
    # Sidebar for inputs
    with st.sidebar:
        st.header("📝 Configuration")
        
        repo_path = st.text_input(
            "Repository Path",
            value=os.getcwd(),
            help="Path to the repository root directory"
        )
        
        target_file = st.text_input(
            "Target File (optional)",
            placeholder="e.g., lib/predict_forecast.py",
            help="Specific file being changed (optional)"
        )
        
        change_description = st.text_area(
            "Change Description",
            placeholder="Describe the code change you want to make...\n\nExample: Remove lag_7 from FEATURE_COLS in lib/predict_forecast.py",
            height=150,
            help="Detailed description of the code change"
        )
        
        analyze_button = st.button("🔍 Analyze Impact", type="primary", use_container_width=True)
    
    # Main content area
    if analyze_button:
        if not change_description.strip():
            st.error("⚠️ Please provide a change description")
            return
        
        if not os.path.exists(repo_path):
            st.error(f"⚠️ Repository path does not exist: {repo_path}")
            return
        
        # Step 1: Gather context
        with st.spinner("📂 Gathering repository context..."):
            try:
                context_string = gather_context(repo_path, target_file if target_file.strip() else None)
            except Exception as e:
                st.error(f"❌ Error gathering context: {e}")
                return
        
        # Step 2: Build prompt
        prompt = f"""You are performing a code impact analysis on this repository.

{context_string}

CHANGE DESCRIPTION:
{change_description}

Analyze every file listed in FILE TREE above.
Return your response in EXACTLY this format, no extra text:

IMPACT REPORT
=============

🔴 DIRECT BREAKS (will crash immediately):
- <file>:<function or line> — <reason>

🟡 INDIRECT BREAKS (behavioral, won't crash but wrong output):
- <file>:<function or line> — <reason>

🟢 SAFE (confirmed no dependency on this change):
- <file> — <reason>

SUMMARY: <one sentence describing total blast radius>"""
        
        # Display prompt in copyable text box
        st.success("✅ Context gathered successfully!")
        st.subheader("📋 Analysis Prompt")
        st.markdown("Copy this prompt and send it to Bob (AI assistant) for analysis:")
        
        st.code(prompt, language="text")
        
        # Copy button hint
        st.info("💡 **Tip**: Click the copy icon in the top-right of the code block above to copy the prompt")
        
        # Store in session state for later use
        st.session_state.prompt = prompt
        st.session_state.change_description = change_description
        st.session_state.target_file = target_file
    
    # Step 3: Response input area
    st.divider()
    st.subheader("📥 Bob's Response")
    st.markdown("Paste Bob's impact analysis response below:")
    
    response_text = st.text_area(
        "Response",
        placeholder="Paste Bob's IMPACT REPORT here...",
        height=300,
        label_visibility="collapsed"
    )
    
    parse_button = st.button("🔍 Parse & Display Report", type="secondary")
    
    # Step 4: Parse and display results
    if parse_button and response_text.strip():
        try:
            parsed_report = parse_impact_report(response_text)
            
            st.divider()
            st.subheader("📊 Impact Analysis Results")
            
            # Render cards
            render_impact_cards(parsed_report)
            
            # Export button
            st.divider()
            if st.button("📥 Export Report as Markdown"):
                change_desc = st.session_state.get("change_description", "")
                target = st.session_state.get("target_file", "")
                markdown_report = export_report_markdown(parsed_report, change_desc, target)
                
                st.download_button(
                    label="⬇️ Download Report",
                    data=markdown_report,
                    file_name=f"breakscan_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                    mime="text/markdown"
                )
        
        except Exception as e:
            st.error(f"❌ Error parsing response: {e}")
            st.exception(e)
    
    elif parse_button:
        st.warning("⚠️ Please paste Bob's response first")
    
    # Footer
    st.divider()
    st.markdown("""
    <div style='text-align: center; color: #666; font-size: 12px;'>
    BreakScan v1.0 | AI-Powered Code Impact Analysis
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()

# Made with Bob
