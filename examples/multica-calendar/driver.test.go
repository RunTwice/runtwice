package service

import (
	"encoding/json"
	"os"
	"testing"
	"time"
)

type probe struct {
	Cron  string
	Zone  string
	After time.Time
}

type record struct {
	Events   []string       `json:"events"`
	Observed map[string]any `json:"observed"`
}

func runProbe(t *testing.T, p probe) record {
	loc, err := time.LoadLocation(p.Zone)
	if err != nil {
		t.Fatal(err)
	}
	local := p.After.In(loc)
	var events []string
	if local.Format("15:04:05.999999999") == "02:55:00" {
		events = append(events, "local 02:55")
	}
	const wall = "2006-01-02 15:04:05.999999999"
	switch local.Format(wall) {
	case local.Add(-time.Hour).Format(wall):
		events = append(events, "same wall time one hour earlier")
	case local.Add(time.Hour).Format(wall):
		events = append(events, "same wall time one hour later")
	default:
		events = append(events, "no one-hour overlap")
	}
	next, err := NextOccurrenceAfterUTC(p.Cron, p.Zone, p.After)
	if err != nil {
		t.Fatal(err)
	}
	events = append(events, "NextOccurrenceAfterUTC returned")
	return record{events, map[string]any{"next": next, "strictly_after": next.After(p.After)}}
}

func TestCalendar(t *testing.T) {
	data, err := os.ReadFile("inputs.json")
	if err != nil {
		t.Fatal(err)
	}
	var inputs map[string]probe
	if err := json.Unmarshal(data, &inputs); err != nil {
		t.Fatal(err)
	}
	results := make(map[string]record)
	for _, name := range []string{"target", "control", "missed"} {
		results[name] = runProbe(t, inputs[name])
	}
	out, err := json.Marshal(results)
	if err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile("results.json", out, 0600); err != nil {
		t.Fatal(err)
	}
}
