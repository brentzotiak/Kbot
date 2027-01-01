use candid::{CandidType, Deserialize};
use ic_cdk::export_candid;

#[derive(CandidType, Deserialize)]
struct WidgetConfig {
    primary_color: String,
    greeting: String,
    position: String,
}

#[ic_cdk::query]
fn get_widget_config(key: String) -> WidgetConfig {
    WidgetConfig {
        primary_color: "#0066cc".to_string(),
        greeting: "Hi! How can we help?".to_string(),
        position: "bottom-right".to_string(),
    }
}

#[ic_cdk::update]
fn update_config(new_config: WidgetConfig) -> bool {
    // Stub: store config somewhere
    true
}

export_candid!();
