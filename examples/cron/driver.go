package cron_test

import (
	"encoding/json"
	"fmt"
	"os"
	"testing"
	"testing/synctest"
	"time"

	"github.com/robfig/cron/v3"
)

type probe struct {
	RemoveMinute *int `json:"remove_minute"`
}

type observation struct {
	OtherPresent bool      `json:"other_present_at_60"`
	Count        int       `json:"main_count_at_60"`
	Main         []float64 `json:"main_minutes"`
	Other        []float64 `json:"other_minutes"`
}

type record struct {
	Events   []string    `json:"events"`
	Observed observation `json:"observed"`
}

func run(p probe) record {
	c := cron.New()
	start := time.Now()
	r := record{Observed: observation{Main: []float64{}, Other: []float64{}}}
	event := func(name string) { r.Events = append(r.Events, name) }

	type call struct {
		job    string
		minute float64
	}
	calls := make(chan call, 8)
	schedule := func(job string, period time.Duration) cron.EntryID {
		return c.Schedule(cron.Every(period), cron.FuncJob(func() {
			calls <- call{job, time.Since(start).Minutes()}
		}))
	}
	main := schedule("main", time.Hour)
	other := schedule("other", 2*time.Hour)
	c.Start()
	defer c.Stop()
	synctest.Wait()

	advance := func(minute int) {
		time.Sleep(time.Until(start.Add(time.Duration(minute) * time.Minute)))
		synctest.Wait()
		for len(calls) > 0 {
			v := <-calls
			event(fmt.Sprintf("%s callback at %g", v.job, v.minute))
			dest := &r.Observed.Main
			if v.job == "other" {
				dest = &r.Observed.Other
			}
			*dest = append(*dest, v.minute)
		}
	}
	bothPending := func() bool {
		return c.Entry(main).Next.Equal(start.Add(time.Hour)) &&
			c.Entry(other).Next.Equal(start.Add(2*time.Hour))
	}
	if bothPending() {
		event("both scheduled")
	}
	for _, minute := range []int{0, 45, 60, 110} {
		advance(minute)
		now := time.Since(start).Minutes()
		if minute == 45 && bothPending() {
			event(fmt.Sprintf("both pending at %g", now))
		}
		if p.RemoveMinute != nil && *p.RemoveMinute == minute {
			present := c.Entry(other).Valid()
			c.Remove(other)
			synctest.Wait()
			if present && !c.Entry(other).Valid() && c.Entry(main).Valid() {
				event(fmt.Sprintf("other removed at %g", time.Since(start).Minutes()))
			}
		}
		if minute == 60 {
			r.Observed.OtherPresent = c.Entry(other).Valid()
			if c.Entry(main).Valid() && r.Observed.OtherPresent {
				event(fmt.Sprintf("both retained at %g", now))
			}
			r.Observed.Count = len(r.Observed.Main)
			event(fmt.Sprintf("checked at %g", now))
		}
	}
	return r
}

func TestBatch(t *testing.T) {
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
		synctest.Test(t, func(t *testing.T) {
			results[name] = run(inputs[name])
		})
	}
	out, err := json.Marshal(results)
	if err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile("results.json", out, 0600); err != nil {
		t.Fatal(err)
	}
}
