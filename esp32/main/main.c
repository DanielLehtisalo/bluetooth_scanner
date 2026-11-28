#include <stdio.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#include "esp_log.h"
#include "nvs_flash.h"
#include "nimble/nimble_port.h"
#include "nimble/nimble_port_freertos.h"
#include "host/ble_hs.h"
#include "esp_timer.h"

static const char *TAG = "esp32";
static uint8_t own_addr_type;

// Sequence number of a packet
static uint32_t seq = 0;

// Formats an address into human readable format.
// Technically a waste of data
static void format_address(const ble_addr_t *addr, char out[18])
{
    snprintf(
        out, 
        18, 
        "%02x:%02x:%02x:%02x:%02x:%02x",
        addr->val[5],
        addr->val[4],
        addr->val[3],
        addr->val[2],
        addr->val[1],
        addr->val[0]
    );
}

static void print_discovery(const struct ble_gap_disc_desc *disc)
{
    char mac[18];
    char dmac[18];    
    char hex[2 * 255 + 1];

    format_address(&disc->addr, mac);
    format_address(&disc->direct_addr, dmac);

    // Copy the advertisement data
    for (int i = 0; i < disc->length_data; ++i)
    {
        sprintf(&hex[2 * i], "%02x", disc->data[i]);
    }
    hex[2 * disc->length_data] = '\0';

    printf(
        "ADV,%" PRIu32 ",%u,%u,%s,%u,%s,%d,%u,%s\n",
        seq++,
        disc->event_type,
        disc->addr.type,
        mac,
        disc->direct_addr.type,
        dmac,
        disc->rssi,
        disc->length_data,
        hex
    );
}

static void start_scan(void);

static int gap_event(struct ble_gap_event *event, void *arg)
{
    switch (event->type) {
    case BLE_GAP_EVENT_DISC:
        print_discovery(&event->disc);
        return 0;

    case BLE_GAP_EVENT_DISC_COMPLETE:
        ESP_LOGW(TAG, "scan ended (reason=%d), restarting", event->disc_complete.reason);
        start_scan();
        return 0;

    default:
        return 0;
    }
}

static void start_scan(void)
{
    struct ble_gap_disc_params params = {0};
    params.passive = 1;
    params.filter_duplicates = 1; // Currently on during testing
    params.itvl = 0;
    params.window = 0;

    int rc = ble_gap_disc(own_addr_type, BLE_HS_FOREVER, &params, gap_event, NULL);
    if (rc != 0) {
        ESP_LOGE(TAG, "ble_gap_disc failed: %d", rc);
    } else {
        ESP_LOGI(TAG, "scanning...");
    }
}

static void on_sync(void)
{
    int rc = ble_hs_id_infer_auto(0, &own_addr_type);
    if (rc != 0) {
        ESP_LOGE(TAG, "could not determine address type: %d", rc);
        return;
    }
    start_scan();
}

static void on_reset(int reason)
{
    ESP_LOGE(TAG, "BLE host reset, reason=%d", reason);
}

static void host_task(void *param)
{
    nimble_port_run();
    nimble_port_freertos_deinit();
}

void
app_main(void)
{
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);

    ESP_ERROR_CHECK(nimble_port_init());
    if (ret != ESP_OK) {
        ESP_LOGE("ERROR", "Failed to init nimble %d ", ret);
        return;
    }

    ble_hs_cfg.sync_cb = on_sync;
    ble_hs_cfg.reset_cb = on_reset;

    nimble_port_freertos_init(host_task);
}