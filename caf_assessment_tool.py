import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from fpdf import FPDF
import base64
import json
import datetime
from io import BytesIO

# ==========================================
# 1. CONFIGURATION & STYLING
# ==========================================
st.set_page_config(
    page_title="NCSC CAF v4.0 Assessment Tool",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for the UI
st.markdown("""
    <style>
    .stMetric {
        background-color: #f0f2f6;
        border-radius: 10px;
        padding: 10px;
    }
    .status-red { background-color: #ffe6e6; color: #d9534f; padding: 5px; border-radius: 5px; font-weight: bold;}
    .status-amber { background-color: #fff3cd; color: #8a6d3b; padding: 5px; border-radius: 5px; font-weight: bold;}
    .status-green { background-color: #dff0d8; color: #3c763d; padding: 5px; border-radius: 5px; font-weight: bold;}
    .status-grey { background-color: #f9f9f9; color: #555; padding: 5px; border-radius: 5px; font-weight: bold;}
    
    .caf-header { font-size: 1.2rem; font-weight: bold; margin-top: 20px; color: #0f2e4e; }
    .caf-sub { font-size: 1rem; color: #444; margin-bottom: 10px; }
    </style>
""", unsafe_allow_html=True)

# ==========================================
# 2. FULL CAF v4.0 DATA SCHEMA
# ==========================================

@st.cache_data
def get_caf_schema():
    """
    Returns the full CAF structure.
    Structure: Objective -> Principle -> Outcome -> Indicators (R/A/G)
    """
    return {
        "A": {
            "title": "Objective A: Managing Risks",
            "principles": {
                "A1": {
                    "title": "A1: Governance",
                    "outcomes": {
                        "A1.a": {
                            "title": "Board Direction",
                            "indicators": {
                                "Red": ["Security not discussed/reported at board level.", "Board discussions based on partial/out-of-date info.", "Security not driven by board direction.", "Senior management consider themselves exempt."],
                                "Green": ["Board provides clear direction/policy.", "Security integrated into risk management.", "Regular, informed board discussions.", "Board-level accountability assigned.", "Security recognised as enabler."]
                            }
                        },
                        "A1.b": {
                            "title": "Roles and Responsibilities",
                            "indicators": {
                                "Red": ["Key roles missing/vacant.", "Staff assigned responsibilities without authority/resources.", "Staff unsure of responsibilities."],
                                "Green": ["Key roles identified and reviewed.", "Capable staff with authority/resources.", "Clear accountability for security."]
                            }
                        },
                        "A1.c": {
                            "title": "Decision-making",
                            "indicators": {
                                "Red": ["Decisions constantly referred up or not made.", "Risks resolved informally/ignored.", "Decision-makers unsure of risk appetite.", "Decisions made in isolation."],
                                "Green": ["Senior management visibility of decisions.", "Decision-makers understand responsibilities/appetite.", "Delegated authority to skilled people.", "Decisions regularly reviewed."]
                            }
                        }
                    }
                },
                "A2": {
                    "title": "A2: Risk Management",
                    "outcomes": {
                        "A2.a": {
                            "title": "Risk Management Process",
                            "indicators": {
                                "Red": ["Assessments not based on defined threat assumptions.", "Assessments are one-off or not done.", "Security dependent solely on assessment completion (tick-box).", "Risks remain unresolved for prolonged periods."],
                                "Amber": ["Process ensures risks identified/managed.", "Assessments informed by known threats.", "Output is clear set of requirements.", "Assessments conducted at significant events."],
                                "Green": ["Process focuses on adverse impact to essential functions.", "Assessments based on understood threat assumptions.", "Detailed understanding of vulnerabilities.", "Assessments are dynamic and updated.", "Process effectiveness reviewed regularly."]
                            }
                        },
                        "A2.b": {
                            "title": "Understanding Threat",
                            "indicators": {
                                "Red": ["Unable to perform threat analysis.", "Do not understand threats to essential functions.", "No defined threat assumptions.", "Threat understanding does not inform risk."],
                                "Amber": ["Perform threat analysis for common threats.", "Understand common attack methods.", "Understanding kept up to date.", "Apply understanding to risk decisions."],
                                "Green": ["Detailed threat analysis (capability/intent).", "Understand methods of capable/well-resourced actors.", "Threat modelling used.", "Steps to detailed threat analysis documented."]
                            }
                        },
                        "A2.c": {
                            "title": "Assurance",
                            "indicators": {
                                "Red": ["Product/service seen as 'silver bullet'.", "Assurance methods applied without understanding limitations.", "Assurance assumed due to lack of prior incidents."],
                                "Green": ["Validate security measures are effective.", "Understand/choose appropriate assurance methods.", "Confidence can be justified to third party.", "Deficiencies prioritized and remedied."]
                            }
                        }
                    }
                },
                "A3": {
                    "title": "A3: Asset Management",
                    "outcomes": {
                        "A3.a": {
                            "title": "Asset Management",
                            "indicators": {
                                "Red": ["Inventories incomplete/non-existent.", "Only certain domains documented.", "Dependencies (IT/OT) not understood.", "Data stored without retention policy.", "Knowledge held by single individuals (no succession)."],
                                "Green": ["All relevant assets inventoried.", "Dependencies on support infrastructure recognized.", "Assets prioritized by importance.", "Responsibility assigned for all assets.", "Managed throughout lifecycle."]
                            }
                        }
                    }
                },
                "A4": {
                    "title": "A4: Supply Chain",
                    "outcomes": {
                        "A4.a": {
                            "title": "Supply Chain Risk",
                            "indicators": {
                                "Red": ["Unknown data held by suppliers.", "No visibility of sub-contractors.", "Contracts do not specify security.", "Suppliers have unrestricted/unmonitored access."],
                                "Amber": ["Understand general supplier risks.", "Know extent of supply chain.", "Suppliers demonstrate security for common threats.", "Contracts include security obligations."],
                                "Green": ["Deep understanding of supply chain & sub-contractors.", "Supplier ownership/nationality considered.", "Risks from capable threat actors considered.", "Proactive contract management."]
                            }
                        },
                        "A4.b": {
                            "title": "Secure Software Development",
                            "indicators": {
                                "Red": ["Supplier unaware of software provenance.", "Little/no testing of updates.", "Vulnerabilities discovered despite easy mitigations."],
                                "Amber": ["Supplier uses secure development principles.", "Limited understanding of provenance.", "Security of dev environments considered.", "Arrangements for timely patches."],
                                "Green": ["Established secure software framework (e.g., SSDF).", "Thorough understanding of provenance/SBOM.", "Testing uses range of approaches (static/dynamic).", "Secure channels for updates.", "Open source software managed."]
                            }
                        }
                    }
                }
            }
        },
        "B": {
            "title": "Objective B: Protecting against Cyber Attack",
            "principles": {
                "B1": {
                    "title": "B1: Policies & Processes",
                    "outcomes": {
                        "B1.a": {
                            "title": "Policy Development",
                            "indicators": {
                                "Red": ["Policies absent/incomplete.", "Not applied consistently.", "Routinely circumvented.", "System security relies on manual user processes."],
                                "Amber": ["Document governance/risk approach.", "Reviewed after major incidents.", "Practical and usable."],
                                "Green": ["Fully document technical/regulatory compliance.", "Embedded throughout organization.", "Reviewed regularly (not just post-incident).", "Systems secure even if user processes fail."]
                            }
                        },
                        "B1.b": {
                            "title": "Policy Implementation",
                            "indicators": {
                                "Red": ["Policies ignored/partially followed.", "Staff unaware of responsibilities.", "No attempt to detect breaches.", "Lack integration."],
                                "Amber": ["Most policies followed/monitored.", "Staff aware of responsibilities.", "Breaches investigated."],
                                "Green": ["All policies followed and evaluated.", "Integrated with HR/trustworthiness.", "Effective communication to all levels.", "Aggregated breaches addressed."]
                            }
                        }
                    }
                },
                "B2": {
                    "title": "B2: Identity & Access",
                    "outcomes": {
                        "B2.a": {
                            "title": "ID Verification & Auth",
                            "indicators": {
                                "Red": ["Weak initial verification.", "Users not individually identifiable.", "Unauthorised access possible.", "Weak authentication (no MFA)."],
                                "Amber": ["Robust initial verification (reasonable confidence).", "Individually identified users.", "MFA for privileged access.", "Regular review (annual)."],
                                "Green": ["Robust verification (high confidence).", "Strictly limited access numbers.", "MFA for ALL users (incl. remote).", "Regular review (6-monthly)."]
                            }
                        },
                        "B2.b": {
                            "title": "Device Management",
                            "indicators": {
                                "Red": ["Unmanaged devices used.", "Privileged ops on unmanaged devices.", "No assurance of third-party devices.", "Physical connection grants access."],
                                "Amber": ["Only corporate devices access essential functions.", "Privileged ops on corporate devices.", "Unknown devices detected."],
                                "Green": ["Privileged ops on PAW (Privileged Access Workstations).", "Independent assurance of third-party devices.", "Certificate-based device identity.", "Regular scans for unknowns."]
                            }
                        },
                        "B2.c": {
                            "title": "Privileged User Mgmt",
                            "indicators": {
                                "Red": ["Privileged identities not managed.", "Weak auth for admins.", "Shared/generic admin accounts.", "Granted 'system-wide' rather than by need."],
                                "Amber": ["MFA for admins.", "Identities known/managed.", "Reviews annually.", "Specific rights granted."],
                                "Green": ["Dedicated separate accounts for admins.", "Closely monitored/managed.", "Temporary/time-bound rights (JIT).", "Activity logged for offline analysis.", "No 'always on' terminals without controls."]
                            }
                        },
                        "B2.d": {
                            "title": "Identity & Access Mgmt (IdAM)",
                            "indicators": {
                                "Red": ["Excessive rights granted.", "Rights not reviewed on role change.", "Leavers retain access.", "Device rights not reviewed."],
                                "Amber": ["Robust procedure for minimum rights.", "Review on role change.", "Access logged.", "Revoke unneeded rights."],
                                "Green": ["Regular audit of procedure.", "Regular interval reviews (annual).", "Logs correlated with other records.", "Unauthorised attempts alerted/investigated."]
                            }
                        }
                    }
                },
                "B3": {
                    "title": "B3: Data Security",
                    "outcomes": {
                        "B3.a": {
                            "title": "Understanding Data",
                            "indicators": {
                                "Red": ["Incomplete knowledge of data.", "Impact of compromise not articulated.", "Important data not identified."],
                                "Amber": ["Catalogued important data.", "Identified who has access.", "Review location/quantity regularly.", "Impact documented."],
                                "Green": ["Catalogued data assisting threat actors.", "Maintain current understanding.", "Remove unnecessary data.", "Understand data links/transit.", "Validate impact statements annually."]
                            }
                        },
                        "B3.b": {
                            "title": "Data in Transit",
                            "indicators": {
                                "Red": ["Unknown data links.", "Data travels unprotected.", "Critical paths have no alternative."],
                                "Amber": ["Identified/protected links.", "Crypto used but limited confidence."],
                                "Green": ["Justified confidence in crypto/protection.", "Alternative paths available for resilience."]
                            }
                        },
                        "B3.c": {
                            "title": "Stored Data",
                            "indicators": {
                                "Red": ["Location of data unknown.", "Vulnerable data unprotected.", "Backups incomplete/untested."],
                                "Amber": ["Copies minimized.", "Physical/technical protection applied.", "Backups allow recovery."],
                                "Green": ["Justified confidence in protection.", "Offline/segregated backups.", "Historic data secured."]
                            }
                        },
                        "B3.d": {
                            "title": "Mobile Data",
                            "indicators": {
                                "Red": ["Unknown mobile devices holding data.", "Unmanaged devices allowed.", "Not technically secured."],
                                "Amber": ["Know which devices hold data.", "Data stored only when necessary.", "Devices technically secured."],
                                "Green": ["Catalogued and controlled devices.", "Best practice config.", "Remote wipe capability."]
                            }
                        },
                        "B3.e": {
                            "title": "Media Sanitisation",
                            "indicators": {
                                "Red": ["Disposal without sanitisation."],
                                "Amber": ["Data removed before disposal."],
                                "Green": ["Catalogue/track devices.", "Sanitisation via assured product/service."]
                            }
                        }
                    }
                },
                "B4": {
                    "title": "B4: System Security",
                    "outcomes": {
                        "B4.a": {
                            "title": "Secure by Design",
                            "indicators": {
                                "Red": ["Not segregated.", "Internet accessible directly.", "Complex data flows.", "Bypass of network controls."],
                                "Amber": ["Appropriate design expertise.", "Strong boundary defences.", "Simple data flows.", "Inputs validated."],
                                "Green": ["Segregated into security zones.", "Designed for recovery.", "Automated decision restrictions.", "Content-based attacks mitigated."]
                            }
                        },
                        "B4.b": {
                            "title": "Secure Configuration",
                            "indicators": {
                                "Red": ["Assets not identified.", "Inconsistent policies.", "Config not recorded.", "Default accounts active."],
                                "Amber": ["Assets documented.", "Secure builds used.", "Changes approved/documented.", "Software verified."],
                                "Green": ["Actively manage configs.", "Conform to baseline/latest good config.", "Regular validation.", "Only permitted software installed."]
                            }
                        },
                        "B4.c": {
                            "title": "Secure Management",
                            "indicators": {
                                "Red": ["Admin from unmanaged devices.", "No technical documentation."],
                                "Amber": ["Admin from separated devices.", "Docs reviewed.", "Malware prevention in place."],
                                "Green": ["Admin from PAWs.", "Docs securely stored.", "Malware prevention (technical/procedural/physical)."]
                            }
                        },
                        "B4.d": {
                            "title": "Vulnerability Management",
                            "indicators": {
                                "Red": ["Exposure not understood.", "External vulns not mitigated.", "Unsupported software not mitigated."],
                                "Amber": ["Current understanding of exposure.", "External vulns patched promptly.", "Temporary mitigations for unsupported."],
                                "Green": ["Track/prioritise all vulns.", "Regular testing (incl third party).", "Maximise use of supported software."]
                            }
                        }
                    }
                },
                "B5": {
                    "title": "B5: Resilient Networks",
                    "outcomes": {
                        "B5.a": {
                            "title": "Resilience Preparation",
                            "indicators": {
                                "Red": ["Limited understanding of restoration.", "No BC/DR plans.", "Plans not assessed."],
                                "Amber": ["Know systems for restoration.", "Know recovery order.", "Plans tested."],
                                "Green": ["Plans tested for practicality (red-teaming).", "Threat intel informs immediate resilience measures."]
                            }
                        },
                        "B5.b": {
                            "title": "Design for Resilience",
                            "indicators": {
                                "Red": ["Not segregated.", "Internet accessible from essential systems.", "Resource limits not understood."],
                                "Amber": ["Logically separated.", "Resource limits mitigated."],
                                "Green": ["Physical/technical segregation.", "Geo-constraints mitigated.", "Regular review of dependencies."]
                            }
                        },
                        "B5.c": {
                            "title": "Backups",
                            "indicators": {
                                "Red": ["Coverage incomplete.", "Infrequent.", "Restoration too slow."],
                                "Amber": ["Secured backups.", "Routinely tested."],
                                "Green": ["Comprehensive/automated.", "Segregated/offline.", "Documented and reviewed."]
                            }
                        }
                    }
                },
                "B6": {
                    "title": "B6: Staff Awareness",
                    "outcomes": {
                        "B6.a": {
                            "title": "Cyber Culture",
                            "indicators": {
                                "Red": ["Staff don't understand contribution.", "Don't know how to raise concerns.", "Fear of reporting.", "Security seen as blocker."],
                                "Amber": ["Execs communicate importance.", "Staff understand contribution.", "Know how to raise issues."],
                                "Green": ["Positive attitudes/behaviours.", "Reporting treated positively.", "Open communication.", "Collaboration."]
                            }
                        },
                        "B6.b": {
                            "title": "Cyber Training",
                            "indicators": {
                                "Red": ["Lack of training.", "Restricted to specific roles.", "Records incomplete.", "Silver bullet mentality."],
                                "Amber": ["Defined training for all.", "Range of techniques.", "Info available."],
                                "Green": ["Training paths for all levels.", "Tracked and refreshed.", "Evaluated for effectiveness.", "Guidance referenced/used."]
                            }
                        }
                    }
                }
            }
        },
        "C": {
            "title": "Objective C: Detecting Cyber Events",
            "principles": {
                "C1": {
                    "title": "C1: Security Monitoring",
                    "outcomes": {
                        "C1.a": {
                            "title": "Logging Sources",
                            "indicators": {
                                "Red": ["Data not collected.", "Cannot audit users.", "Traffic not monitored.", "Logs not available."],
                                "Amber": ["Some data collected.", "Traffic crossing boundary monitored.", "Most logs queryable."],
                                "Green": ["Based on threat understanding.", "Host and network monitoring.", "Synchronised time.", "Logs enriched."]
                            }
                        },
                        "C1.b": {
                            "title": "Securing Logs",
                            "indicators": {
                                "Red": ["Easily edited/deleted.", "Access not controlled/monitored.", "No retention policy."],
                                "Amber": ["Only authorised access.", "Retention defined.", "Reasons for access defined."],
                                "Green": ["Access limited to business need.", "Self-protection of logging architecture.", "Analysis on copies.", "Integrity verified."]
                            }
                        },
                        "C1.c": {
                            "title": "Generating Alerts",
                            "indicators": {
                                "Red": ["Updates not applied.", "Alerts not prioritised.", "IoCs not detected.", "Logs monitored frequently."],
                                "Amber": ["Detect IoCs.", "Some updates applied.", "Alerts prioritised.", "Regular monitoring."],
                                "Green": ["Detect IoCs + abnormalities.", "All updates prompt.", "Real-time enrichment.", "Rules customisable/tuned.", "Near real-time monitoring."]
                            }
                        },
                        "C1.d": {
                            "title": "Triage",
                            "indicators": {
                                "Red": ["No triage.", "No categorisation.", "No SOPs.", "No records."],
                                "Amber": ["Investigate some tools.", "SOPs for common cases.", "Records kept.", "Understanding of normal behaviour."],
                                "Green": ["Investigate all tools.", "SOPs for all plausible cases.", "Triage drives improvements.", "Deep understanding of threats."]
                            }
                        },
                        "C1.e": {
                            "title": "Personnel Skills",
                            "indicators": {
                                "Red": ["No personnel.", "No specialist skills.", "Lack awareness of essential function.", "Overwhelmed/fatigue."],
                                "Amber": ["Basic investigative skills.", "Can report.", "Follow workflows.", "Deal with workload."],
                                "Green": ["Defined roles/skills.", "Empowered to investigate.", "Drive new collection.", "Identify improvements."]
                            }
                        },
                        "C1.f": {
                            "title": "Threat Intelligence",
                            "indicators": {
                                "Red": ["No threat intel.", "Unreliable/not actioned.", "No understanding of abnormalities."],
                                "Amber": ["Know effectiveness.", "Use abnormalities from past attacks.", "Receive updates."],
                                "Green": ["Share feedback.", "Risk-based selection.", "Contextualise intel.", "Understand normal behaviour fully.", "Share intel with community."]
                            }
                        }
                    }
                },
                "C2": {
                    "title": "C2: Threat Hunting",
                    "outcomes": {
                        "C2.a": {
                            "title": "Threat Hunting",
                            "indicators": {
                                "Red": ["No resources.", "No capability.", "No structure."],
                                "Amber": ["Resources identified.", "Occasional deployment.", "Follow methods."],
                                "Green": ["BAU deployment.", "Matches risk frequency.", "Hunts become automated detections.", "Post-hunt analysis."]
                            }
                        }
                    }
                }
            }
        },
        "D": {
            "title": "Objective D: Minimising Impact",
            "principles": {
                "D1": {
                    "title": "D1: Response & Recovery",
                    "outcomes": {
                        "D1.a": {
                            "title": "Response Plan",
                            "indicators": {
                                "Red": ["Not documented.", "Does not include essential functions.", "Not understood."],
                                "Amber": ["Covers essential functions.", "Covers known attacks.", "Understood by response staff."],
                                "Green": ["Based on thorough risk assessment.", "Comprehensive lifecycle.", "Integrated with business plans.", "Communicated."]
                            }
                        },
                        "D1.b": {
                            "title": "Response Capability",
                            "indicators": {
                                "Red": ["Inadequate resources.", "Team not equipped.", "Inadequate backups.", "Key roles not duplicated."],
                                "Green": ["Resources understood/available.", "Info available for decisions.", "Skills/Authority present.", "External support if necessary."]
                            }
                        },
                        "D1.c": {
                            "title": "Testing & Exercising",
                            "indicators": {
                                "Red": ["Test only discrete parts.", "Not routine.", "Outputs not used."],
                                "Green": ["Based on past incidents/threat intel.", "Documented/validated.", "Refine plans."]
                            }
                        }
                    }
                },
                "D2": {
                    "title": "D2: Lessons Learned",
                    "outcomes": {
                        "D2.a": {
                            "title": "Post Incident Analysis",
                            "indicators": {
                                "Red": ["Root cause not identified.", "No formal process.", "Theories formed early (bias).", "Blame focus."],
                                "Green": ["Routine/Comprehensive.", "Consider all factors (org/tech/human).", "Data available.", "'What if' scenarios."]
                            }
                        },
                        "D2.b": {
                            "title": "Driving Improvements",
                            "indicators": {
                                "Red": ["Lessons not captured.", "Improvements not implemented.", "Knee-jerk reactions.", "Wait for severe incident."],
                                "Green": ["Documented process.", "Covers governance/tech/people.", "Update plans.", "Prioritised.", "Learn from sector."]
                            }
                        }
                    }
                }
            }
        }
    }

# ==========================================
# 3. STATE MANAGEMENT
# ==========================================

def init_session_state():
    if 'assessment_data' not in st.session_state:
        st.session_state['assessment_data'] = {}  # Format: {indicator_text: boolean}
    if 'notes_data' not in st.session_state:
        st.session_state['notes_data'] = {} # Format: {outcome_id: string}
    if 'meta_data' not in st.session_state:
        st.session_state['meta_data'] = {
            "organization": "",
            "system_name": "",
            "assessor": "",
            "date": str(datetime.date.today())
        }

def save_assessment_to_json():
    export_pack = {
        "meta": st.session_state['meta_data'],
        "assessment": st.session_state['assessment_data'],
        "notes": st.session_state['notes_data']
    }
    return json.dumps(export_pack, indent=4)

def load_assessment_from_json(uploaded_file):
    try:
        data = json.load(uploaded_file)
        st.session_state['meta_data'] = data.get('meta', {})
        st.session_state['assessment_data'] = data.get('assessment', {})
        st.session_state['notes_data'] = data.get('notes', {})
        st.success("Assessment loaded successfully!")
    except Exception as e:
        st.error(f"Error loading file: {e}")

# ==========================================
# 4. SCORING LOGIC (STRICT NCSC)
# ==========================================

def calculate_outcome_status(outcome_indicators, selection_map):
    """
    Logic:
    1. ANY Red indicator checked -> 'Not Achieved' (Red)
    2. ALL Green indicators checked AND NO Red indicators checked -> 'Achieved' (Green)
    3. If Amber exists:
       - If NO Red Checked AND ALL Amber Checked -> 'Partially Achieved' (Amber)
       - Else -> 'Working Towards' (Grey/Yellow) - (This handles cases with some greens but not all, or some ambers)
    4. If Amber does NOT exist:
       - If NO Red Checked AND Some Green Checked -> 'Working Towards'
    """
    
    red_indicators = outcome_indicators.get("Red", [])
    amber_indicators = outcome_indicators.get("Amber", [])
    green_indicators = outcome_indicators.get("Green", [])
    
    # 1. Check Reds
    for ind in red_indicators:
        if selection_map.get(ind, False):
            return "Not Achieved", "status-red"

    # 2. Check Greens (Must have ALL)
    all_greens = True
    if not green_indicators: all_greens = False # Should ideally have greens
    
    for ind in green_indicators:
        if not selection_map.get(ind, False):
            all_greens = False
            break
            
    if all_greens:
        return "Achieved", "status-green"

    # 3. Check Ambers (If they exist)
    if amber_indicators:
        all_ambers = True
        for ind in amber_indicators:
            if not selection_map.get(ind, False):
                all_ambers = False
                break
        if all_ambers:
            return "Partially Achieved", "status-amber"

    # 4. Fallback
    return "Working Towards", "status-grey"

def calculate_principle_score(principle_data, selection_map):
    """
    Returns score (0-100) for visualization.
    Achieved = 100%
    Partial = 50%
    Working Towards = 25%
    Not Achieved = 0%
    """
    total_outcomes = len(principle_data['outcomes'])
    if total_outcomes == 0: return 0
    
    total_score = 0
    for _, out_data in principle_data['outcomes'].items():
        status, _ = calculate_outcome_status(out_data['indicators'], selection_map)
        if status == "Achieved":
            total_score += 100
        elif status == "Partially Achieved":
            total_score += 50
        elif status == "Working Towards":
            total_score += 25
            
    return total_score / total_outcomes

# ==========================================
# 5. PDF REPORT
# ==========================================

class CAFReport(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 16)
        self.cell(0, 10, 'NCSC CAF v4.0 Assessment Report', 0, 1, 'C')
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')

    def chapter_title(self, title):
        self.set_font('Arial', 'B', 12)
        self.set_fill_color(220, 230, 240)
        self.cell(0, 8, title, 0, 1, 'L', 1)
        self.ln(2)

    def outcome_row(self, title, status, notes):
        self.set_font('Arial', 'B', 10)
        self.cell(120, 6, title, 0, 0)
        
        # Color logic for PDF
        self.set_font('Arial', 'B', 10)
        if status == "Not Achieved":
            self.set_text_color(200, 0, 0)
        elif status == "Achieved":
            self.set_text_color(0, 128, 0)
        elif status == "Partially Achieved":
            self.set_text_color(200, 140, 0)
        else:
            self.set_text_color(100, 100, 100)
            
        self.cell(0, 6, status, 0, 1)
        self.set_text_color(0, 0, 0) # Reset
        
        if notes:
            self.set_font('Arial', 'I', 9)
            self.multi_cell(0, 5, f"Notes: {notes}")
        self.ln(3)

def generate_pdf_report(schema, assessment, notes, meta):
    pdf = CAFReport()
    pdf.add_page()
    
    # Meta
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 10, f"Organization: {meta.get('organization', 'N/A')}", 0, 1)
    pdf.cell(0, 10, f"System: {meta.get('system_name', 'N/A')}", 0, 1)
    pdf.cell(0, 10, f"Assessor: {meta.get('assessor', 'N/A')}", 0, 1)
    pdf.cell(0, 10, f"Date: {meta.get('date', 'N/A')}", 0, 1)
    pdf.ln(5)
    
    for obj_key, obj_val in schema.items():
        pdf.set_font('Arial', 'B', 14)
        pdf.set_text_color(0, 50, 100)
        pdf.cell(0, 10, obj_val['title'], 0, 1)
        pdf.set_text_color(0, 0, 0)
        
        for prin_key, prin_val in obj_val['principles'].items():
            pdf.chapter_title(prin_val['title'])
            
            for out_key, out_val in prin_val['outcomes'].items():
                status, _ = calculate_outcome_status(out_val['indicators'], assessment)
                pdf.outcome_row(f"{out_key}: {out_val['title']}", status, notes.get(out_key, ""))
            
            pdf.ln(2)
            
    return pdf.output(dest='S').encode('latin-1')

# ==========================================
# 6. UI RENDERERS
# ==========================================

def render_home():
    st.title("🛡️ NCSC CAF Assessment Tool (v4.0)")
    st.markdown("### Complete Framework Edition")
    st.markdown("""
    This tool covers **Objectives A-D**, including all Principles and Outcomes.
    
    **Scoring Logic (Strict NCSC):**
    * **Not Achieved (Red):** Triggered if *any* Red indicator is present.
    * **Achieved (Green):** Triggered only if *all* Green indicators are present AND *no* Reds.
    * **Partially Achieved (Amber):** Triggered if *all* Amber indicators are present (and no Reds).
    * **Working Towards:** Selected some Green/Amber but criteria for full status not met.
    """)
    
    with st.expander("📁 File Management", expanded=True):
        col1, col2 = st.columns(2)
        with col1:
            uploaded = st.file_uploader("Upload Previous Assessment (JSON)", type=['json'])
            if uploaded:
                load_assessment_from_json(uploaded)
        with col2:
            st.text_input("Organization", key="meta_org", value=st.session_state['meta_data']['organization'], on_change=lambda: st.session_state['meta_data'].update({"organization": st.session_state.meta_org}))
            st.text_input("System Name", key="meta_sys", value=st.session_state['meta_data']['system_name'], on_change=lambda: st.session_state['meta_data'].update({"system_name": st.session_state.meta_sys}))

def render_assessment(schema):
    st.title("📝 Assessment Workbook")
    
    # Create tabs for Objectives A, B, C, D
    obj_tabs = st.tabs([schema[k]['title'] for k in schema])
    
    for idx, obj_key in enumerate(schema):
        obj_data = schema[obj_key]
        with obj_tabs[idx]:
            # Principles
            for prin_key, prin_data in obj_data['principles'].items():
                with st.expander(prin_data['title'], expanded=False):
                    
                    # Outcomes
                    for out_key, out_data in prin_data['outcomes'].items():
                        st.markdown(f"<div class='caf-header'>{out_key}: {out_data['title']}</div>", unsafe_allow_html=True)
                        
                        # Status Calculation
                        status, style_class = calculate_outcome_status(out_data['indicators'], st.session_state['assessment_data'])
                        st.markdown(f"Status: <span class='{style_class}'>{status}</span>", unsafe_allow_html=True)
                        
                        # Indicators (Columns)
                        cols = st.columns(3)
                        
                        # RED
                        with cols[0]:
                            if "Red" in out_data['indicators']:
                                st.markdown("**:red[Not Achieved (Red)]**")
                                for ind in out_data['indicators']['Red']:
                                    val = st.session_state['assessment_data'].get(ind, False)
                                    if st.checkbox(f"❌ {ind}", value=val, key=f"{out_key}_R_{ind}"):
                                        st.session_state['assessment_data'][ind] = True
                                    else:
                                        st.session_state['assessment_data'][ind] = False
                        
                        # AMBER
                        with cols[1]:
                            if "Amber" in out_data['indicators']:
                                st.markdown("**:orange[Partially Achieved (Amber)]**")
                                for ind in out_data['indicators']['Amber']:
                                    val = st.session_state['assessment_data'].get(ind, False)
                                    if st.checkbox(f"⚠️ {ind}", value=val, key=f"{out_key}_A_{ind}"):
                                        st.session_state['assessment_data'][ind] = True
                                    else:
                                        st.session_state['assessment_data'][ind] = False
                            else:
                                st.markdown("*(No Amber Indicators)*")

                        # GREEN
                        with cols[2]:
                            if "Green" in out_data['indicators']:
                                st.markdown("**:green[Achieved (Green)]**")
                                for ind in out_data['indicators']['Green']:
                                    val = st.session_state['assessment_data'].get(ind, False)
                                    if st.checkbox(f"✅ {ind}", value=val, key=f"{out_key}_G_{ind}"):
                                        st.session_state['assessment_data'][ind] = True
                                    else:
                                        st.session_state['assessment_data'][ind] = False

                        # Notes
                        note_val = st.session_state['notes_data'].get(out_key, "")
                        st.text_area("Assessor Notes / Evidence", value=note_val, key=f"note_{out_key}", height=68, on_change=lambda k=out_key: st.session_state['notes_data'].update({k: st.session_state[f"note_{k}"]}))
                        st.divider()

def render_dashboard(schema):
    st.title("📊 Executive Dashboard")
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        # Radar Chart Calculation
        r_vals = []
        theta_vals = []
        
        for obj in schema.values():
            for p_key, p_val in obj['principles'].items():
                score = calculate_principle_score(p_val, st.session_state['assessment_data'])
                r_vals.append(score)
                theta_vals.append(p_key)
                
        fig = go.Figure(data=go.Scatterpolar(
            r=r_vals,
            theta=theta_vals,
            fill='toself',
            name='Compliance'
        ))
        fig.update_layout(
            polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
            showlegend=False,
            margin=dict(t=20, b=20, l=40, r=40)
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Summary")
        # Counts
        counts = {"Not Achieved": 0, "Working Towards": 0, "Partially Achieved": 0, "Achieved": 0}
        total = 0
        
        for obj in schema.values():
            for p in obj['principles'].values():
                for out in p['outcomes'].values():
                    s, _ = calculate_outcome_status(out['indicators'], st.session_state['assessment_data'])
                    counts[s] += 1
                    total += 1
        
        st.metric("Total Outcomes", total)
        st.metric("Achieved", counts["Achieved"], delta_color="normal")
        st.metric("Partial", counts["Partially Achieved"], delta_color="off")
        st.metric("Not Achieved", counts["Not Achieved"], delta_color="inverse")

def main():
    init_session_state()
    schema = get_caf_schema()
    
    with st.sidebar:
        st.header("Navigation")
        page = st.radio("Go to:", ["Home", "Assessment", "Dashboard", "Export"])
        st.divider()
        st.info(f"System: {st.session_state['meta_data'].get('system_name', 'Not Set')}")
    
    if page == "Home":
        render_home()
    elif page == "Assessment":
        render_assessment(schema)
    elif page == "Dashboard":
        render_dashboard(schema)
    elif page == "Export":
        st.title("📤 Reports & Data")
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Save Data")
            st.download_button("Download JSON", save_assessment_to_json(), file_name="caf_data.json", mime="application/json")
            
        with col2:
            st.subheader("Generate PDF")
            if st.button("Generate Report"):
                pdf_data = generate_pdf_report(schema, st.session_state['assessment_data'], st.session_state['notes_data'], st.session_state['meta_data'])
                b64 = base64.b64encode(pdf_data).decode()
                href = f'<a href="data:application/octet-stream;base64,{b64}" download="CAF_Report.pdf">Click to Download PDF</a>'
                st.markdown(href, unsafe_allow_html=True)

if __name__ == "__main__":
    main()