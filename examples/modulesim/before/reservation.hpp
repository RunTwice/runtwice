#pragma once

#include <functional>
#include <utility>

class Reservation {
public:
    using Schedule = std::function<void(int)>;

    Reservation(int deadline, Schedule schedule)
        : deadline_(deadline), schedule_(std::move(schedule)) {
        schedule_(deadline_);
    }

    bool renew(int deadline) {
        if (!active_ || deadline <= deadline_) return false;
        deadline_ = deadline;
        schedule_(deadline_);
        return true;
    }

    void on_timeout(int scheduled_deadline) {
        // Original behavior accepts every delivered timeout.
        (void)scheduled_deadline;
        active_ = false;
    }

    bool active() const { return active_; }

private:
    int deadline_;
    Schedule schedule_;
    bool active_ = true;
};
