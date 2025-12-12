"use client"

import { Ubuntu } from "next/font/google"
import { useState } from "react"

import Link from "next/link"
import Image from "next/image"
import CountUp from "react-countup"
import { useCookies } from "react-cookie"
import toast from "react-hot-toast"

import "@/styles/Homepage.css"
import "@/styles/Rainbow.css"
import "@/styles/Text.css"

import { useSession } from "@/providers/Session"
import FriendsList from "@/components/FriendsList"
import UserSearchBar from "@/components/UserSearchBar"
import History from "@/components/History"
import { API_URL, getAssetUrl } from "@/lib/api"

import Loading from "./loading"

const ubu = Ubuntu ({
	subsets: ["latin"],
	weight: "700",
	preload: false
})

function Home(): React.JSX.Element {
	const { session, status } = useSession()
	const [username, setUsername] = useState("")
	const [isLoading, setIsLoading] = useState(false)
	const [cookies, setCookie] = useCookies(["session"])

	const handleLogin = async () => {
		if (!username.trim() || username.length < 2) {
			toast.error("Username must be at least 2 characters")
			return
		}

		setIsLoading(true)
		try {
			const response = await fetch(
				`${API_URL}/api/users/`,
				{
					method: "POST",
					headers: { "Content-Type": "application/json" },
					body: JSON.stringify({ login: username.trim() })
				}
			)

			const data = await response.json()

			if (response.status !== 200) {
				throw new Error(data.message || "Login failed")
			}

			// Handle 2FA if required
			if (data["wait!"] === "yo I need dfa bro") {
				const dfa = prompt("Enter your 2FA code:")
				if (dfa) {
					const dfaResponse = await fetch(
						`${API_URL}/api/users/`,
						{
							method: "POST",
							headers: { "Content-Type": "application/json" },
							body: JSON.stringify({ login: username.trim(), dfa })
						}
					)
					const dfaData = await dfaResponse.json()
					if (dfaResponse.status !== 200) {
						throw new Error(dfaData.message || "2FA failed")
					}
					setCookie("session", dfaData.access_token, { sameSite: "strict", secure: true })
				}
			} else {
				setCookie("session", data.access_token, { sameSite: "strict", secure: true })
				if (data.login !== username.trim()) {
					toast.success(`Logged in as ${data.login}`)
				}
			}
		} catch (e: any) {
			toast.error(e.message || "Something went wrong")
		} finally {
			setIsLoading(false)
		}
	}

	const handleKeyPress = (e: React.KeyboardEvent) => {
		if (e.key === "Enter") {
			handleLogin()
		}
	}

	if (status == "loading") {
		return <Loading />
	}

	else if (status == "connected" && session) {
		{/* --------------------------- CONNECTED -------------------------- */}
		return (
			<main className="homepage-left-wrapper">

				<div className="history-bento space-between-btn-4">
					<div className="vstack gap-3 scrollab">
						<History />
					</div>
				</div>

				<Link href="/game">
					<button className={ "big-button " + ubu.className }>
						<span className="stroke rainbow-text">PLAY</span>
					</button>
				</Link>

				<div className="homepage-right-wrapper">
					<div className="profile-bento spaceX-between-btn-2">
						<div className="pfp-ranking">
							<Link href="/profile">
								<div
									className="rounded-circle bg-cover"
									style={{
										backgroundImage: `url("${getAssetUrl(session.avatar)}")`,
										backgroundSize: "cover",
										backgroundPosition: "center center",
										backgroundRepeat: "no-repeat",
										width: "70px",
										height: "70px"
									}}
								/>
							</Link>
							<Image priority className="rank"
								src={"/assets/ranking/challenger_1.png"}
								width={31}
								height={31}
								alt="Challenger 1"
							/>
						</div>
						<div className="pseudo-trophy-wrapper truncate">
							<h3 style={{fontSize: "1.5rem", lineHeight: "2rem"}}>{session.display_name}</h3>
							<div className="trophies">
								<CountUp duration={5} className="truncate" style={{paddingLeft: "0.5rem", paddingRight: "0.5rem"}} end={session.trophies} />
								<Image priority
									src={"/assets/ranking/trophy.png"}
									width={35}
									height={35}
									alt="Trophy"
									placeholder="blur"
									blurDataURL="/assets/ranking/trophy.png"
								/>
							</div>
						</div>
					</div>

					<div className="friends-bento">
						<UserSearchBar />
						<FriendsList />
					</div>

				</div>

			</main>
		)
	}

	else {
		{/* ------------------------ NOT CONNECTED ------------------------- */}
		return (
			<main>
				<div className="not-connected-wrapper">
					<div className="row">
						<div className="col-7 col-xl-8 col-xxl-9">
							<h1 className="fw-bold custom-font-size text-light">Welcome</h1>
							<h1 className="fw-bold custom-font-size text-light">to our</h1>
							<h1 className="fw-bold custom-font-size text-light">Pong Game.</h1>
						</div>
						<div className="col-5 col-xl-4 col-xxl-3 align-items-center align-self-center mt-5">
							<div className="login-form d-flex flex-column gap-3">
								<input
									type="text"
									className="form-control"
									placeholder="Enter your username"
									value={username}
									onChange={(e) => setUsername(e.target.value)}
									onKeyPress={handleKeyPress}
									maxLength={20}
									disabled={isLoading}
								/>
								<button
									type="button"
									className="btn btn-primary btn-lg"
									onClick={handleLogin}
									disabled={isLoading || username.length < 2}
								>
									{isLoading ? "Loading..." : "Play Now"}
								</button>
							</div>
						</div>
					</div>
				</div>
			</main>
		)
		{/* ---------------------------------------------------------------- */}
	}
}

export default Home

